"""Collect two separate roles' evidence for a sealed wooden type chest."""
from pydantic import BaseModel
from core.errors import DomainError
from domain.stock import Ref,chest


class OpeningInput(BaseModel):
    code:Ref
    wax_ref:Ref
    opening_slip:Ref


class WitnessInput(BaseModel):
    witness_ref:Ref


def opening(conn,code):
    row=conn.execute("SELECT * FROM chest_openings WHERE code=%s",(code,)).fetchone()
    if not row:
        raise DomainError(404,"Chest opening request not found")
    return row


def witnesses(conn,code):
    return conn.execute("SELECT * FROM opening_witnesses WHERE opening_code=%s ORDER BY witness_role",(code,)).fetchall()


def request(conn,chest_code,body,actor):
    original=chest(conn,chest_code,lock=True)
    if original["wax_ref"]!=body.wax_ref:
        raise DomainError(409,"Original seal identifier does not match the chest")
    return conn.execute("INSERT INTO chest_openings VALUES (%s,%s,%s,%s,%s) RETURNING *",
                        (body.code,chest_code,body.wax_ref,body.opening_slip,actor)).fetchone()


def witness(conn,code,body,actor):
    entry=opening(conn,code)
    chest(conn,entry["chest_code"],lock=True)
    return conn.execute("INSERT INTO opening_witnesses(opening_code,witness_role,witnessed_by,witness_ref) "
                        "VALUES (%s,%s,%s,%s) RETURNING *",
                        (code,actor["role"],actor["username"],body.witness_ref)).fetchone()
