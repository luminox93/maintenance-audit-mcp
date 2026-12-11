"""독립 검사: 판정 결과를 믿지 않고 새 읽기 전용 연결로 원자료를 다시 읽는다.

판정 결과에서는 승인·반려 건의 요청 번호만 받는다. 문구는 decision_draft에서,
맞는 값은 상품·검수 규칙표·서류·표시 사항에서 다시 읽는다.
"""

from ...constants import DEMO_AS_OF, VERDICT_APPROVE, VERDICT_REJECT
from ...db import run_sql
from ..db import connect_listing_readonly
from .rules import find_failures

ACTIONABLE = (VERDICT_APPROVE, VERDICT_REJECT)


def _draft_text(conn, request_id):
    rows = run_sql(conn, "SELECT draft_text FROM decision_draft WHERE request_id = :request_id",
                   {"request_id": request_id})
    return rows[0]["draft_text"] if rows else None


def check(db_path, decisions, as_of=DEMO_AS_OF):
    """승인·반려 판정 건마다 {request_id, passed, failures}를 돌려준다."""
    request_ids = [d["request_id"] for d in decisions if d["verdict"] in ACTIONABLE]
    conn = connect_listing_readonly(db_path)
    try:
        results = []
        for request_id in request_ids:
            failures = find_failures(conn, request_id, _draft_text(conn, request_id), as_of)
            results.append({"request_id": request_id, "passed": not failures,
                            "failures": failures})
        return results
    finally:
        conn.close()
