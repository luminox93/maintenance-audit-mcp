"""open_issues: 열린 정비 요청과 닫는 문구 초안 유무(v_open_request)."""

from typing import Any

from ..constants import EQUIPMENT_ID_RE
from ..db import run_sql
from ._common import read_rows, require_pattern

OPEN_ISSUES_SQL = """
SELECT o.request_id, o.equipment_id, o.opened_at, o.symptom,
       EXISTS (SELECT 1 FROM close_draft AS d WHERE d.request_id = o.request_id) AS has_draft
FROM v_open_request AS o
WHERE :equipment_id IS NULL OR o.equipment_id = :equipment_id
ORDER BY o.opened_at, o.request_id
"""


def open_issues(equipment_id: str | None = None) -> dict[str, Any]:
    """열린 정비 요청 목록. has_draft는 닫는 문구 초안이 있으면 true. 장비 번호로 좁힐 수 있다."""

    def fetch(conn):
        checked = require_pattern("equipment_id", equipment_id, EQUIPMENT_ID_RE, allow_none=True)
        rows = run_sql(conn, OPEN_ISSUES_SQL, {"equipment_id": checked})
        return [{**row, "has_draft": bool(row["has_draft"])} for row in rows]

    return read_rows(fetch)
