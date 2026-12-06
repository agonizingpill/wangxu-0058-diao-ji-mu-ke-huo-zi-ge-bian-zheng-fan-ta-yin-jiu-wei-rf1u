"""Record quantified ink-side imbalance and adjudicated lattice edge samples."""
from enum import StrEnum
from typing import Annotated
from pydantic import BaseModel,Field,StringConstraints
from core.errors import DomainError
from domain.stock import Ref

Glyphs=Annotated[str,StringConstraints(strip_whitespace=True,pattern=r"^[a-z0-9|<>+_=-]{8,140}$")]


class Direction(StrEnum):
    FORWARD="forward"
    MIRRORED="mirrored"


class Signal(BaseModel):
    glyph_trace:Glyphs
    ink_balance:float=Field(ge=-1,le=1)


class TrainingInput(Signal):
    code:Ref
    plate_marker:Ref|None=None
    orientation:Direction


class LateCorrectionInput(BaseModel):
    plate_marker:Ref|None=None
    glyph_trace:Glyphs|None=None
    ink_balance:float|None=Field(default=None,ge=-1,le=1)
    orientation:Direction|None=None


def exemplar(conn,code):
    row=conn.execute("SELECT * FROM reading_exemplars WHERE code=%s",(code,)).fetchone()
    if not row:
        raise DomainError(404,"Reading exemplar not found")
    return row


def add(conn,body,actor):
    if body.plate_marker is not None:
        _require_plate(conn,body.plate_marker)
    return conn.execute(
        "INSERT INTO reading_exemplars(code,glyph_trace,ink_balance,orientation,plate_marker,"
        "decided_by) VALUES (%s,%s,%s,%s,%s,%s) RETURNING *",
        (body.code,body.glyph_trace,body.ink_balance,body.orientation.value,body.plate_marker,actor),
    ).fetchone()


def _require_plate(conn,plate_marker):
    plates={row["plate_marker"] for row in conn.execute("SELECT plate_marker FROM wood_type_frames")}
    if plate_marker not in plates:
        raise DomainError(409,"Exemplar plate marker must name an original plate")


def correct(conn,code,body,actor):
    """Supersede an adjudication, keeping the old revision as evidence for re-calibration."""
    prior=exemplar(conn,code)
    if body.plate_marker is not None and body.plate_marker!=prior["plate_marker"]:
        _require_plate(conn,body.plate_marker)
    changes={field:value for field,value in body.model_dump(exclude_none=True).items()}
    if "orientation" in changes:
        changes["orientation"]=changes["orientation"].value
    if not changes:
        raise DomainError(422,"A correction must change at least one adjudication field")
    if all(prior[field]==value for field,value in changes.items()):
        return {"exemplar":prior,"changed":False}
    conn.execute(
        "INSERT INTO edge_exemplar_history"
        "(exemplar_code,revision,plate_marker,glyph_trace,ink_balance,orientation,replaced_by) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s)",
        (code,prior["revision"],prior["plate_marker"],prior["glyph_trace"],prior["ink_balance"],
         prior["orientation"],actor),
    )
    merged={**{field:prior[field] for field in ("plate_marker","glyph_trace","ink_balance","orientation")},
            **changes}
    return {"exemplar":conn.execute(
        "UPDATE reading_exemplars SET plate_marker=%s,glyph_trace=%s,ink_balance=%s,orientation=%s,"
        "revision=revision+1,decided_by=%s,decided_at=now() WHERE code=%s RETURNING *",
        (merged["plate_marker"],merged["glyph_trace"],merged["ink_balance"],merged["orientation"],actor,code),
    ).fetchone(),"changed":True}
