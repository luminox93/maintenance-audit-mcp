"""판정: 검수 판정 초안마다 승인(approve)·반려(reject)·보류(hold)를 정한다.

보류 이유는 둘이다.
- supplement_pending: 이 요청의 보완 서류를 기준일까지 받지 못했다.
- repeat_rejection: 이 상품의 공급사가 같은 반려 사유로 기준 수 이상 반려됐다(정정 반영).
보류가 아니면 초안 문구의 결정을 그대로 따른다. 문구 내용 검사는 check.py가 따로 한다.
"""

from ...constants import (DEMO_AS_OF, MALFORMED_CLOSE_TEXT, QUERY_REPEAT_REJECTION,
                          QUERY_SUPPLEMENT_WAITING, REPEAT_REJECT_MIN_COUNT, VERDICT_HOLD)
from ...db import run_sql
from ..db import run_listing_query
from ..decision_text import parse_decision_text

_DRAFTS_SQL = """
SELECT d.request_id, d.draft_text, p.vendor_id
FROM decision_draft AS d
JOIN listing_request AS q ON q.request_id = d.request_id
JOIN product AS p ON p.product_id = q.product_id
ORDER BY d.request_id
"""


def judge(conn, as_of=DEMO_AS_OF, min_count=REPEAT_REJECT_MIN_COUNT):
    drafts = run_sql(conn, _DRAFTS_SQL)
    waiting = {row["request_id"]
               for row in run_listing_query(conn, QUERY_SUPPLEMENT_WAITING, {"as_of": as_of})}
    repeat_vendors = {row["vendor_id"] for row in run_listing_query(
        conn, QUERY_REPEAT_REJECTION, {"min_count": min_count})}
    decisions = []
    for draft in drafts:
        reasons = []
        if draft["request_id"] in waiting:
            reasons.append("supplement_pending")
        if draft["vendor_id"] in repeat_vendors:
            reasons.append("repeat_rejection")
        parsed = parse_decision_text(draft["draft_text"])
        if parsed is None:
            reasons.append(MALFORMED_CLOSE_TEXT)
        verdict = VERDICT_HOLD if reasons else parsed.verdict
        decisions.append({"request_id": draft["request_id"], "draft_text": draft["draft_text"],
                          "verdict": verdict, "reasons": reasons})
    return decisions
