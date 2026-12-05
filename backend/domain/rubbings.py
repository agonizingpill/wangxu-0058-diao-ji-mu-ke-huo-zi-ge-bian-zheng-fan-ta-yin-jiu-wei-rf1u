"""Bind each measured impression sheet to its actual plate identifier."""
from core.errors import DomainError
from domain.stock import Ref,frame
from domain.trace_samples import Signal


class RubbingInput(Signal):
    code:Ref
    plate_marker:Ref
    sheet_ref:Ref


def rubbing(conn,code):
    row=conn.execute("SELECT * FROM edge_rubbings WHERE code=%s",(code,)).fetchone()
    if not row:
        raise DomainError(404,"Rubbing sheet not found")
    return row


def register(conn,code,body,actor):
    asset=frame(conn,code,lock=True)
    if body.plate_marker!=asset["plate_marker"]:
        raise DomainError(409,"Rubbing plate number differs from the original inventory marker")
    return conn.execute("INSERT INTO edge_rubbings(code,frame_code,plate_marker,glyph_trace,ink_balance,sheet_ref,captured_by) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING *",
                        (body.code,code,body.plate_marker,body.glyph_trace,body.ink_balance,body.sheet_ref,actor)).fetchone()
