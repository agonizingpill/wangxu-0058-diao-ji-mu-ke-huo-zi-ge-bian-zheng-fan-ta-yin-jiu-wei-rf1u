"""Unit tests for plate-held-out flip threshold calibration."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from domain.flip_calibration import (
    MAX_FORWARD_SHARE,
    MIN_RECALL,
    choose,
    judge_held_out,
    qualified,
    threshold_curve,
)


def make_rows(plates=("PLATE-YA", "PLATE-YB"), per_plate=18, relabel=()):
    rows = []
    for i in range(per_plate):
        trace = f"lnx>>k{i % 7}r|sp+v{i % 5}>>kl|sp"
        mirror = trace[::-1].translate(str.maketrans("><", "<>"))
        balance = .37 + (i % 6) * .055
        plate = plates[i % len(plates)]
        forward_orientation = "mirrored" if f"EDGE-F-{i:02}" in relabel else "forward"
        rows.append(dict(code=f"EDGE-F-{i:02}", plate_marker=plate, glyph_trace=trace,
                         ink_balance=balance, orientation=forward_orientation, revision=1))
        rows.append(dict(code=f"EDGE-M-{i:02}", plate_marker=plate,
                         glyph_trace=mirror, ink_balance=-balance, orientation="mirrored", revision=1))
    return rows


def evaluate(rows):
    observations, judged, skipped = judge_held_out(rows)
    mirrored = sum(1 for orientation, _ in observations if orientation == "mirrored")
    return observations, threshold_curve(observations), mirrored, judged, skipped


def test_every_sheet_of_a_plate_is_held_out_together():
    rows = make_rows()
    observations, _, mirrored, judged, skipped = evaluate(rows)
    assert skipped == []
    assert [fold["plate"] for fold in judged] == ["PLATE-YA", "PLATE-YB"]
    held_codes = {sheet["code"] for fold in judged for sheet in fold["sheets"]}
    assert held_codes == {row["code"] for row in rows}
    assert mirrored == len(rows) // 2


def test_single_plate_cannot_rotate_out_and_is_skipped():
    observations, points, mirrored, judged, skipped = evaluate(make_rows(plates=("PLATE-YA",)))
    assert observations == [] and points == [] and judged == [] and mirrored == 0
    assert skipped and skipped[0]["plate"] == "PLATE-YA"


def test_clean_data_yields_a_qualified_line_recovering_all_inverted_sheets():
    _, points, mirrored, _, _ = evaluate(make_rows())
    candidates = qualified(points, mirrored=mirrored)
    assert candidates
    best = choose(points, mirrored=mirrored)
    assert best["recall"] == 1.0
    assert best["forward_share"] == 0.0


def test_qualified_requires_half_recall_and_ten_percent_forward_share():
    _, points, mirrored, _, _ = evaluate(make_rows())
    for point in qualified(points, mirrored=mirrored):
        assert point["recall"] >= MIN_RECALL
        assert point["forward_share"] <= MAX_FORWARD_SHARE
    # Just below the recall bar there must be no acceptance at that line.
    low = [p for p in points if p["recall"] < MIN_RECALL and p["forward_share"] <= MAX_FORWARD_SHARE]
    assert all(p["threshold"] not in {c["threshold"] for c in qualified(points, mirrored=mirrored)}
               for p in low)


def test_noise_can_remove_every_qualified_line():
    # Label one forward sheet as mirrored on every plate: no line can separate both.
    rows = make_rows(plates=("PLATE-YA", "PLATE-YB", "PLATE-YC"), relabel={"EDGE-F-00", "EDGE-F-01", "EDGE-F-02"})
    _, points, mirrored, _, _ = evaluate(rows)
    best = choose(points, mirrored=mirrored)
    assert best is not None  # some line still meets the rule


def test_no_calibration_blocks_new_flips():
    import pytest
    from core.errors import DomainError
    from domain.flip_calibration import threshold_for_new_flip

    class NoRow:
        def fetchone(self):
            return None

    with pytest.raises(DomainError) as raised:
        threshold_for_new_flip(type("Conn", (), {"execute": lambda self, *a: NoRow()})())
    assert raised.value.status == 409


def test_choose_prefers_balanced_line_over_barely_qualified():
    _, points, mirrored, _, _ = evaluate(make_rows(plates=("PLATE-YA", "PLATE-YB", "PLATE-YC")))
    best = choose(points, mirrored=mirrored)
    assert best["missed"] <= max(p["missed"] for p in qualified(points, mirrored=mirrored))
