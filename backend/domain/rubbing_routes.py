"""Expose rubbing intake and independently approved training sheets."""
from fastapi import APIRouter,Depends
from core.access import allow
from core.db import transaction
from domain.rubbings import RubbingInput,register,rubbing
from domain.trace_samples import TrainingInput,add

router=APIRouter(tags=["Edge ink impressions"])


@router.post("/edge-examples",status_code=201)
def baseline(body:TrainingInput,actor=Depends(allow("admin"))):
    """Add an adjudicated teaching sheet; recalibration is a separate supervisor action."""
    with transaction() as conn:
        return add(conn,body,actor["username"])


@router.post("/frames/{code}/rubbings",status_code=201)
def press(code:str,body:RubbingInput,actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return register(conn,code,body,actor["username"])


@router.get("/rubbings/{code}")
def inspect(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return rubbing(conn,code)
