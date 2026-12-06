"""Expose initial-frame flip threshold calibration and suspension."""
from fastapi import APIRouter,Depends
from core.access import allow
from core.db import transaction
from domain.flip_calibration import current,recalibrate,suspend

router=APIRouter(tags=["Frame flip calibration"])


@router.get("/flip-calibrations/current")
def see(_actor=Depends(allow())):
    with transaction() as conn:
        row=current(conn)
        if row is None:
            return {"status":"unset","threshold":None,"flips":"legacy 0.70"}
        return row


@router.post("/flip-calibrations/recalculate",status_code=201)
def recalculate(actor=Depends(allow("admin"))):
    with transaction() as conn:
        return recalibrate(conn,actor=actor["username"],trigger="manual")


@router.post("/flip-calibrations/suspend",status_code=201)
def stop(actor=Depends(allow("admin"))):
    with transaction() as conn:
        return suspend(conn,reason="Suspended by supervisor pending recalibration",
                       trigger="manual",actor=actor["username"])
