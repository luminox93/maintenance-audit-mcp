"""waiting_parts: 기준일까지 받지 않은 부품 신청(질의 05)."""

from typing import Any

from ..constants import DEMO_AS_OF, QUERY_WAITING_PARTS
from ..db import run_query
from ._common import read_rows, require_date


def waiting_parts(as_of: str = DEMO_AS_OF) -> dict[str, Any]:
    """기준일(YYYY-MM-DD) 끝까지 받지 않은 부품 신청과 기다린 날 수."""

    def fetch(conn):
        checked = require_date("as_of", as_of)
        return run_query(conn, QUERY_WAITING_PARTS, {"as_of": checked})

    return read_rows(fetch)
