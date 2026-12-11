"""listing_document_status: 증빙 서류 유효 상태(질의 02)."""

from typing import Any

from ...constants import DEMO_AS_OF, DOCUMENT_STATES, PRODUCT_ID_RE, QUERY_DOCUMENT_STATUS
from ...tools._common import require_choice, require_date, require_pattern
from ..db import run_listing_query
from ._common import read_listing_rows


def listing_document_status(product_id: str | None = None, as_of: str = DEMO_AS_OF,
                            state: str | None = None) -> dict[str, Any]:
    """기준일(YYYY-MM-DD)에 서류가 유효(valid)한지 지났는지(expired) 돌려준다. 상품·상태로 좁힐 수 있다."""

    def fetch(conn):
        params = {
            "product_id": require_pattern("product_id", product_id, PRODUCT_ID_RE,
                                          allow_none=True),
            "as_of": require_date("as_of", as_of),
            "state": require_choice("state", state, DOCUMENT_STATES, allow_none=True),
        }
        return run_listing_query(conn, QUERY_DOCUMENT_STATUS, params)

    return read_listing_rows(fetch)
