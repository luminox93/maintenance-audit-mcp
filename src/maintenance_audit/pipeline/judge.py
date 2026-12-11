"""판정: 닫는 문구 초안마다 닫을지(close) 보류할지(hold) 정한다.

보류 이유는 둘이다.
- recurrence: 이 요청이 앞 요청 정비 뒤 재발 기간 안에 다시 열린 요청이다.
- waiting_part: 이 요청의 부품 신청이 기준일까지 오지 않았다.
판정은 문구 내용을 보지 않는다. 문구 검사는 check.py가 따로 한다.
"""

from ..constants import (
    DEMO_AS_OF,
    QUERY_RECURRENCE,
    QUERY_WAITING_PARTS,
    RECURRENCE_WINDOW_DAYS,
    VERDICT_CLOSE,
    VERDICT_HOLD,
)
from ..db import run_query, run_sql


def judge(conn, as_of=DEMO_AS_OF, window_days=RECURRENCE_WINDOW_DAYS):
    drafts = run_sql(conn, "SELECT request_id, draft_text FROM close_draft ORDER BY request_id")
    recurred = {row["next_request_id"]
                for row in run_query(conn, QUERY_RECURRENCE, {"window_days": window_days})}
    waiting = {row["request_id"]
               for row in run_query(conn, QUERY_WAITING_PARTS, {"as_of": as_of})}
    decisions = []
    for draft in drafts:
        request_id = draft["request_id"]
        reasons = []
        if request_id in recurred:
            reasons.append("recurrence")
        if request_id in waiting:
            reasons.append("waiting_part")
        decisions.append({"request_id": request_id, "draft_text": draft["draft_text"],
                          "verdict": VERDICT_HOLD if reasons else VERDICT_CLOSE,
                          "reasons": reasons})
    return decisions
