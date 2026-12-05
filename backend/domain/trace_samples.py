"""Record quantified ink-side imbalance and the continuous lattice edge record."""
from enum import StrEnum
from typing import Annotated
from pydantic import BaseModel,Field,StringConstraints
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
    orientation:Direction


def add(conn,body):
    return conn.execute("INSERT INTO reading_exemplars VALUES (%s,%s,%s,%s) RETURNING *",
                        (body.code,body.glyph_trace,body.ink_balance,body.orientation.value)).fetchone()
