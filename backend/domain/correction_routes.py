"""Expose original-plate correction and independent reproof approval."""
from fastapi import APIRouter,Depends
from core.access import allow
from core.db import transaction
from domain.corrections import CorrectionInput,FinishInput,adjust,correction,finish

router=APIRouter(tags=["Physical reorientation"])


@router.post("/frames/{code}/corrections",status_code=201)
def move(code:str,body:CorrectionInput,actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return adjust(conn,code,body,actor["username"])


@router.post("/corrections/{code}/sign")
def confirm(code:str,body:FinishInput,actor=Depends(allow("admin"))):
    with transaction() as conn:
        return finish(conn,code,body,actor["username"])


@router.get("/corrections/{code}")
def see(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return correction(conn,code)
