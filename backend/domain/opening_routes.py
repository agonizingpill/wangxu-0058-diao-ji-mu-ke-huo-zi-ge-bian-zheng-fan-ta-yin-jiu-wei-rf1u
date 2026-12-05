"""Expose a sealed chest opening request and both physical witnesses."""
from fastapi import APIRouter,Depends
from core.access import allow
from core.db import transaction
from domain.openings import OpeningInput,WitnessInput,opening,request,witness,witnesses

router=APIRouter(tags=["Dual-role chest opening"])


@router.post("/chests/{code}/openings",status_code=201)
def open_stock(code:str,body:OpeningInput,actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return request(conn,code,body,actor["username"])


@router.post("/openings/{code}/witnesses",status_code=201)
def verify(code:str,body:WitnessInput,actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return witness(conn,code,body,actor)


@router.get("/openings/{code}")
def audit(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return {**opening(conn,code),"witnesses":witnesses(conn,code)}
