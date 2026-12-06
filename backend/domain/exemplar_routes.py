"""Expose adjudicated plate teaching samples and late corrections."""
from fastapi import APIRouter,Depends
from core.access import allow
from core.db import transaction
from domain.flip_calibration import recalibrate,suspend
from domain.trace_samples import LateCorrectionInput,correct,exemplar

router=APIRouter(tags=["Edge ink impressions"])


@router.get("/edge-examples/{code}")
def see(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return exemplar(conn,code)


@router.patch("/edge-examples/{code}")
def revise(code:str,body:LateCorrectionInput,actor=Depends(allow("admin"))):
    """A late adjudication pauses new flips, then reopens only a qualified line."""
    with transaction() as conn:
        change=correct(conn,code,body,actor["username"])
        if not change["changed"]:
            return change
        prior_active=conn.execute(
            "SELECT * FROM frame_flip_calibrations WHERE active ORDER BY id DESC LIMIT 1"
        ).fetchone()
        change["suspended"]=suspend(conn,reason="Late adjudication correction received",
                                    trigger="late_correction",actor=actor["username"])
        change["paused_state"]=(
            {"threshold":prior_active["threshold"],"calibration_id":prior_active["id"]}
            if prior_active and prior_active["status"]=="qualified" else {"threshold":None,"calibration_id":None}
        )
    with transaction() as conn:
        recalibrated=recalibrate(conn,actor=actor["username"],trigger="late_correction")
    change["calibration"]=recalibrated
    if recalibrated["status"]=="qualified":
        change["flips"]="enabled"
        change["threshold"]=recalibrated["threshold"]
    else:
        change["flips"]="suspended"
        change["threshold"]=None
    return change
