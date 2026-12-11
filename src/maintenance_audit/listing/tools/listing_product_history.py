"""listing_product_history: 상품 하나의 검수 이력(질의 01)."""

from typing import Any

from ...constants import PRODUCT_ID_RE, QUERY_PRODUCT_REVIEW_HISTORY
from ...tools._common import require_pattern
from ..db import run_listing_query
from ._common import read_listing_rows


def listing_product_history(product_id: str) -> dict[str, Any]:
    """상품 번호(S-0000 꼴) 하나의 검수 요청·검수 기록을 정정 기록을 반영해 시간 순서로 돌려준다."""

    def fetch(conn):
        checked = require_pattern("product_id", product_id, PRODUCT_ID_RE)
        return run_listing_query(conn, QUERY_PRODUCT_REVIEW_HISTORY, {"product_id": checked})

    return read_listing_rows(fetch)
