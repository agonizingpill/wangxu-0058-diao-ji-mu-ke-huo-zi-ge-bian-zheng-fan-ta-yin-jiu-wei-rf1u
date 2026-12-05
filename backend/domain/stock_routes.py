"""Expose chest inventory and physical frame labels."""
from fastapi import APIRouter,Depends
from core.access import allow
from core.db import transaction
from domain.stock import ChestInput,FrameInput,chest,frame

router=APIRouter(tags=["Wooden types and chests"])


@router.post("/chests",status_code=201)
def add(body:ChestInput,_actor=Depends(allow("admin"))):
    with transaction() as conn:
        return conn.execute("INSERT INTO type_chests VALUES (%s,%s,%s) RETURNING *",
                            (body.code,body.label,body.wax_ref)).fetchone()


@router.post("/chests/{code}/frames",status_code=201)
def register(code:str,body:FrameInput,_actor=Depends(allow("admin"))):
    with transaction() as conn:
        chest(conn,code,lock=True)
        return conn.execute("INSERT INTO wood_type_frames VALUES (%s,%s,%s,'unset') RETURNING *",
                            (body.code,code,body.plate_marker)).fetchone()


@router.get("/frames/{code}")
def identify(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return frame(conn,code)
