"""listing_supplement_waiting: 받지 못한 보완 서류 요청(질의 05)."""

from typing import Any

from ...constants import DEMO_AS_OF, QUERY_SUPPLEMENT_WAITING
from ...tools._common import require_date
from ..db import run_listing_query
from ._common import read_listing_rows


def listing_supplement_waiting(as_of: str = DEMO_AS_OF) -> dict[str, Any]:
    """기준일(YYYY-MM-DD)까지 받지 못한 보완 서류 요청과 기다린 날 수."""

    def fetch(conn):
        checked = require_date("as_of", as_of)
        return run_listing_query(conn, QUERY_SUPPLEMENT_WAITING, {"as_of": checked})

    return read_listing_rows(fetch)
