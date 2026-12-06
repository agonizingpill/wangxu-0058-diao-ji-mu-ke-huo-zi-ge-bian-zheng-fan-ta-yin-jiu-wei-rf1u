"""Reorient the original plate after dual opening and a matched second proof."""
from pydantic import BaseModel
from core.errors import DomainError
from domain.analyses import lookup
from domain.flip_calibration import threshold_for_new_flip
from domain.openings import opening,witnesses
from domain.rubbings import rubbing
from domain.stock import Ref,chest,frame
from domain.trace_samples import Direction


class CorrectionInput(BaseModel):
    code:Ref
    opening_code:Ref
    original_rubbing:Ref
    alignment_ref:Ref


class FinishInput(BaseModel):
    confirmed_rubbing:Ref


def correction(conn,code):
    row=conn.execute("SELECT * FROM frame_corrections WHERE code=%s",(code,)).fetchone()
    if not row:
        raise DomainError(404,"Frame correction not found")
    return row


def adjust(conn,code,form,actor):
    base=frame(conn,code)
    chest(conn,base["chest_code"],lock=True)
    frame(conn,code,lock=True)
    opened=opening(conn,form.opening_code)
    if opened["chest_code"]!=base["chest_code"] or len(witnesses(conn,form.opening_code))!=2:
        raise DomainError(409,"The original chest must have a dual-witness opening")
    print_=rubbing(conn,form.original_rubbing)
    if print_["frame_code"]!=code:
        raise DomainError(409,"Initial proof must belong to the original plate")
    diagnosing=lookup(conn,form.original_rubbing)
    threshold,calibration=threshold_for_new_flip(conn)
    if diagnosing["orientation"]!=Direction.MIRRORED or diagnosing["probability"]<threshold:
        raise DomainError(409,"Correction requires a supported mirrored original impression")
    return conn.execute(
        "INSERT INTO frame_corrections(code,frame_code,opening_code,original_rubbing,alignment_ref,"
        "oriented_by,calibration_id,threshold_used,probability_used,diagnosis_orientation,decided_at) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,now()) RETURNING *",
        (form.code,code,form.opening_code,form.original_rubbing,form.alignment_ref,actor,
         calibration,threshold,diagnosing["probability"],diagnosing["orientation"]),
    ).fetchone()


def finish(conn,code,form,actor):
    current=correction(conn,code)
    frame(conn,current["frame_code"],lock=True)
    current=correction(conn,code)
    if current["accepted_by"] or actor==current["oriented_by"]:
        raise DomainError(409,"Reorientation needs an unsigned correction and separate reviewer")
    print_=rubbing(conn,form.confirmed_rubbing)
    if print_["frame_code"]!=current["frame_code"] or print_["created_at"]<=current["oriented_at"]:
        raise DomainError(409,"Reproof must identify the same original plate after physical orientation")
    diagnosis=lookup(conn,form.confirmed_rubbing)
    if diagnosis["orientation"]!=Direction.FORWARD or diagnosis["probability"]<.70:
        raise DomainError(409,"Reproof has not verified a forward impression")
    conn.execute("UPDATE wood_type_frames SET locked_direction='forward' WHERE code=%s",(current["frame_code"],))
    return conn.execute("UPDATE frame_corrections SET confirmed_rubbing=%s,accepted_by=%s,accepted_at=now() WHERE code=%s RETURNING *",
                        (form.confirmed_rubbing,actor,code)).fetchone()
