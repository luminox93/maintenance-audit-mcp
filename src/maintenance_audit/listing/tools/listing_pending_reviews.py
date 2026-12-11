"""listing_pending_reviews: 검수 대기 요청과 판정 문구 초안 유무(v_pending_request)."""

from typing import Any

from ...constants import VENDOR_ID_RE
from ...db import run_sql
from ...tools._common import require_pattern
from ._common import read_listing_rows

PENDING_SQL = """
SELECT q.request_id, q.product_id, p.vendor_id, p.category_id, q.requested_at,
       EXISTS (SELECT 1 FROM decision_draft AS d WHERE d.request_id = q.request_id) AS has_draft
FROM v_pending_request AS q
JOIN product AS p ON p.product_id = q.product_id
WHERE :vendor_id IS NULL OR p.vendor_id = :vendor_id
ORDER BY q.requested_at, q.request_id
"""


def listing_pending_reviews(vendor_id: str | None = None) -> dict[str, Any]:
    """검수 대기 요청 목록. has_draft는 판정 문구 초안이 있으면 true. 공급사 번호(V-00 꼴)로 좁힐 수 있다."""

    def fetch(conn):
        checked = require_pattern("vendor_id", vendor_id, VENDOR_ID_RE, allow_none=True)
        rows = run_sql(conn, PENDING_SQL, {"vendor_id": checked})
        return [{**row, "has_draft": bool(row["has_draft"])} for row in rows]

    return read_listing_rows(fetch)
