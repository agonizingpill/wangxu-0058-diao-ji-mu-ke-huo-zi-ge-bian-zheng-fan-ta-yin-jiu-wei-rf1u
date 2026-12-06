"""Recalibrate the initial-rubbing flip threshold from plate-held-out adjudications."""
from psycopg.types.json import Jsonb
from core.errors import DomainError
from domain.ngram_model import (
    MIN_EXAMPLES_PER_SIDE,
    fit_classifier,
    mirrored_probabilities,
    training_digest,
)
from domain.trace_samples import Direction

MIN_RECALL = 0.50
MAX_FORWARD_SHARE = 0.10
CALIBRATION_LOCK = 884302


def eligible(conn):
    """Only adjudicated teaching sheets that carry an original plate marker can rotate out."""
    return conn.execute(
        "SELECT * FROM reading_exemplars WHERE plate_marker IS NOT NULL ORDER BY plate_marker, code"
    ).fetchall()


def current(conn, *, required=False):
    row = conn.execute(
        "SELECT * FROM frame_flip_calibrations WHERE active ORDER BY id DESC LIMIT 1"
    ).fetchone()
    if required and not row:
        raise DomainError(409, "No flip threshold calibration has been established")
    return row


def threshold_for_new_flip(conn):
    """Return the line that governs a new frame flip, or refuse while suspended."""
    conn.execute("SELECT pg_advisory_xact_lock(%s)", (CALIBRATION_LOCK,))
    active = current(conn)
    if active is None:
        raise DomainError(409, "Frame flips await an initial threshold calibration")
    if active["status"] != "qualified":
        raise DomainError(409, "Frame flips are suspended pending recalibration")
    return float(active["threshold"]), active["id"]


def judge_held_out(rows):
    """Hold out every sheet of one plate at a time and judge it blind with the rest."""
    plates = sorted({row["plate_marker"] for row in rows})
    observations = []
    judged = []
    skipped = []
    for plate in plates:
        training = [row for row in rows if row["plate_marker"] != plate]
        held = [row for row in rows if row["plate_marker"] == plate]
        if held and any(
            sum(row["orientation"] == direction.value for row in training) < MIN_EXAMPLES_PER_SIDE
            for direction in Direction
        ):
            skipped.append({"plate": plate, "reason": "too few training examples per rubbing side"})
            continue
        chars, model = fit_classifier(training)
        fold = []
        for row, probability in zip(
            held, mirrored_probabilities(chars, model, held), strict=True
        ):
            observations.append((row["orientation"], probability))
            fold.append({"code": row["code"], "orientation": row["orientation"],
                         "mirrored_probability": probability})
        judged.append({"plate": plate, "sheets": fold})
    return observations, judged, skipped


def threshold_curve(observations):
    """Score every hundredth of a probability point against the two workshop limits."""
    mirrored = sum(1 for orientation, _ in observations if orientation == Direction.MIRRORED.value)
    if not observations or not mirrored:
        return []
    points = []
    for step in range(1, 100):
        threshold = step / 100
        true_flips = sum(
            1 for orientation, probability in observations
            if orientation == Direction.MIRRORED.value and probability >= threshold
        )
        forward_flips = sum(
            1 for orientation, probability in observations
            if orientation == Direction.FORWARD.value and probability >= threshold
        )
        missed = mirrored - true_flips
        recall = true_flips / mirrored if mirrored else 0.0
        forward_share = forward_flips / (true_flips + forward_flips) if true_flips + forward_flips else 0.0
        precision = true_flips / (true_flips + forward_flips) if true_flips + forward_flips else 0.0
        f1 = 2 * true_flips / (2 * true_flips + forward_flips + missed) if mirrored else 0.0
        mirrors_above = [p for o, p in observations
                         if o == Direction.MIRRORED.value and p >= threshold]
        forwards_below = [p for o, p in observations
                          if o == Direction.FORWARD.value and p < threshold]
        gaps = []
        if mirrors_above:
            gaps.append(min(mirrors_above) - threshold)
        if forwards_below:
            gaps.append(threshold - max(forwards_below))
        margin = min(gaps) if gaps else 0.0
        points.append({
            "threshold": threshold,
            "recall": recall,
            "precision": precision,
            "forward_share": forward_share,
            "f1": f1,
            "margin": margin,
            "flipped": true_flips + forward_flips,
            "missed": missed,
            "true_flips": true_flips,
            "forward_flips": forward_flips,
        })
    return points


def qualified(points, *, mirrored):
    """Accept only lines that recover half the inverted sheets with a lean forward share."""
    if not mirrored:
        return []
    return [
        point for point in points
        if point["recall"] >= MIN_RECALL and point["forward_share"] <= MAX_FORWARD_SHARE
    ]


def choose(points, *, mirrored):
    """Among qualified lines, fewest misjudged flips wins; then fewest missed sheets."""
    candidates = qualified(points, mirrored=mirrored)
    if not candidates:
        return None
    return min(
        candidates,
        key=lambda point: (
            point["missed"] + point["forward_flips"],
            point["missed"],
            -point["margin"],
            -point["threshold"],
        ),
    )


def _release(conn):
    conn.execute("UPDATE frame_flip_calibrations SET active=false WHERE active")


def _record(conn, *, status, threshold, point, digest, metrics, reason, trigger, actor):
    _release(conn)
    return conn.execute(
        "INSERT INTO frame_flip_calibrations"
        "(purpose,status,threshold,recall,precision,forward_share,mirrored_sheets,"
        "forward_sheets,plate_count,training_digest,metrics,reason,trigger,computed_by) "
        "VALUES ('initial',%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
        (
            status,
            threshold,
            point["recall"] if point else None,
            point["precision"] if point else None,
            point["forward_share"] if point else None,
            metrics["mirrored_sheets"],
            metrics["forward_sheets"],
            metrics["plate_count"],
            digest,
            Jsonb(metrics),
            reason,
            trigger,
            actor,
        ),
    ).fetchone()


def suspend(conn, *, reason, trigger, actor):
    """Immediately stop accepting new flips until a fresh line is confirmed."""
    conn.execute("SELECT pg_advisory_xact_lock(%s)", (CALIBRATION_LOCK,))
    rows = eligible(conn)
    plates = sorted({row["plate_marker"] for row in rows})
    return _record(conn,
        status="suspended",
        threshold=None,
        point=None,
        digest=training_digest(rows),
        metrics={
            "plates": plates,
            "plate_count": len(plates),
            "mirrored_sheets": sum(row["orientation"] == Direction.MIRRORED.value for row in rows),
            "forward_sheets": sum(row["orientation"] == Direction.FORWARD.value for row in rows),
            "suspended": True,
        },
        reason=reason,
        trigger=trigger,
        actor=actor,
    )


def recalibrate(conn, *, actor, trigger="manual"):
    """Blind-judge each plate in turn and publish the best qualified initial-flip line."""
    conn.execute("SELECT pg_advisory_xact_lock(%s)", (CALIBRATION_LOCK,))
    rows = eligible(conn)
    observations, judged, skipped = judge_held_out(rows)
    mirrored = sum(1 for orientation, _ in observations if orientation == Direction.MIRRORED.value)
    common_metrics = {
        "plates": judged,
        "skipped_plates": skipped,
        "plate_count": len(judged),
        "mirrored_sheets": mirrored,
        "forward_sheets": len(observations) - mirrored,
        "rule": {
            "min_recall": MIN_RECALL,
            "max_forward_share": MAX_FORWARD_SHARE,
        },
    }
    digest = training_digest(rows)

    if not rows:
        return _record(
            conn, status="suspended", threshold=None, point=None, digest=digest,
            metrics={**common_metrics, "qualified_thresholds": 0},
            reason="No plate-marked adjudicated teaching sheets are available",
            trigger=trigger, actor=actor,
        )
    if not observations:
        return _record(
            conn, status="suspended", threshold=None, point=None, digest=digest,
            metrics={**common_metrics, "qualified_thresholds": 0},
            reason="No plate can be held out without starving the other plates of examples",
            trigger=trigger, actor=actor,
        )

    points = threshold_curve(observations)
    candidates = qualified(points, mirrored=mirrored)
    lessons = {
        **common_metrics,
        "qualified_thresholds": len(candidates),
        "qualified_range": (
            [candidates[0]["threshold"], candidates[-1]["threshold"]] if candidates else None
        ),
    }
    best = choose(points, mirrored=mirrored)
    if best is None:
        return _record(
            conn, status="suspended", threshold=None, point=None, digest=digest,
            metrics=lessons,
            reason=(
                "No threshold recovers at least half the inverted sheets "
                "while keeping forward sheets within one tenth of recommendations"
            ),
            trigger=trigger, actor=actor,
        )
    return _record(
        conn, status="qualified", threshold=best["threshold"], point=best, digest=digest,
        metrics={**lessons, "selected": best},
        reason=None, trigger=trigger, actor=actor,
    )
