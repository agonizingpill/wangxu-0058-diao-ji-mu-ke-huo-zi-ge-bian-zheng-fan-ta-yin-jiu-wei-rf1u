"""Expose worker-backed direction analysis and reproduced probabilities."""
from fastapi import APIRouter,Depends
from core.access import allow
from core.db import transaction
from domain.analyses import lookup,queue

router=APIRouter(tags=["Rubbing direction"])


@router.post("/rubbings/{code}/read",status_code=202)
def start(code:str,_actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return {"job":queue(conn,code)}


@router.get("/rubbings/{code}/read")
def see(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return lookup(conn,code)
