"""Dispatch physical-frame classification jobs."""
from core.errors import DomainError
from domain.analyses import calculate


def run(conn,kind,payload):
    if kind=="read_edge":
        return calculate(conn,payload["code"])
    raise DomainError(422,"Unknown rubbing work order")
