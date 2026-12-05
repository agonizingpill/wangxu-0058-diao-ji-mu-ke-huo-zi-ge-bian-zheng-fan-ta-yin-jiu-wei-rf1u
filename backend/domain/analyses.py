"""Retain immutable evidence for each classified rubbing sheet."""
from psycopg.types.json import Jsonb
from core.errors import DomainError
from core.jobs import enqueue
from domain.ngram_model import infer
from domain.rubbings import rubbing
from domain.stock import frame


def lookup(conn,code,*,required=True):
    row=conn.execute("SELECT * FROM edge_diagnostics WHERE rubbing_code=%s",(code,)).fetchone()
    if required and not row:
        raise DomainError(409,"Rubbing needs an evaluated direction")
    return row


def queue(conn,code):
    rubbing(conn,code)
    return enqueue(conn,"read_edge",{"code":code})


def calculate(conn,code):
    sheet=rubbing(conn,code)
    frame(conn,sheet["frame_code"],lock=True)
    prior=lookup(conn,code,required=False)
    if prior:
        return prior
    probability,count,vocab,digest=infer(conn,sheet)
    selected=max(probability,key=probability.get)
    return conn.execute("INSERT INTO edge_diagnostics VALUES (%s,%s,%s,%s,%s) RETURNING *",
                        (code,selected,probability[selected],digest,
                         Jsonb({"classes":probability,"training_rows":count,"ngram_terms":vocab}))).fetchone()
