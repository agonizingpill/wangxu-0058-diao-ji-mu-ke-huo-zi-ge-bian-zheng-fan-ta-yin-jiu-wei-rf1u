"""Record original wooden chests and individual lockable plates."""
from typing import Annotated
from pydantic import BaseModel,Field,StringConstraints
from core.errors import DomainError

Ref=Annotated[str,StringConstraints(strip_whitespace=True,pattern=r"^[A-Z0-9-]{3,36}$")]


class ChestInput(BaseModel):
    code:Ref
    label:str=Field(min_length=3,max_length=80)
    wax_ref:Ref


class FrameInput(BaseModel):
    code:Ref
    plate_marker:Ref


def chest(conn,code,*,lock=False):
    q="SELECT * FROM type_chests WHERE code=%s"
    found=conn.execute(q+(" FOR UPDATE" if lock else ""),(code,)).fetchone()
    if not found:
        raise DomainError(404,"Original wood chest not found")
    return found


def frame(conn,code,*,lock=False):
    q="SELECT * FROM wood_type_frames WHERE code=%s"
    found=conn.execute(q+(" FOR UPDATE" if lock else ""),(code,)).fetchone()
    if not found:
        raise DomainError(404,"Wood type frame not found")
    return found
