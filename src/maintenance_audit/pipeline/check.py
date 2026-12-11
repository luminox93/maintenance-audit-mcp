"""독립 검사: 판정 결과를 믿지 않고 새 읽기 전용 연결로 원자료를 다시 읽는다.

판정 결과에서는 close 건의 요청 번호만 받는다. 문구는 close_draft에서,
맞는 값은 정비 요청·정비 기록(정정 반영)에서 다시 읽는다.
두 번째 판정기는 환경 변수가 있을 때만 돌고, passed 계산에는 쓰지 않는다.
"""

from ..constants import VERDICT_CLOSE
from ..db import connect_readonly, run_sql
from .close_text import expected_state, find_failures
from .second_opinion import second_opinion_from_env


def _draft_text(conn, request_id):
    rows = run_sql(conn, "SELECT draft_text FROM close_draft WHERE request_id = :request_id",
                   {"request_id": request_id})
    return rows[0]["draft_text"] if rows else None


def second_opinion_state(conn, request_id, text):
    """두 번째 판정기에 넘길 state: 닫는 문구와 원자료에서 다시 읽은 맞는 값."""
    return {"close_text": text, "record": expected_state(conn, request_id)}


def _with_second_opinion(conn, result, text, opinion):
    noul = opinion.ask(second_opinion_state(conn, result["request_id"], text))
    agrees = None if noul is None else noul >= opinion.threshold
    result["second_opinion"] = {
        "noul": noul,
        "model": opinion.model,
        "needs_human": agrees is not None and agrees != result["passed"],
    }
    return result


def check(db_path, decisions, opinion=None):
    """close 판정 건마다 {request_id, passed, failures}를 돌려준다.

    opinion: None이면 환경 변수로 정하고, False면 두 번째 판정기를 끈다.
    """
    if opinion is None:
        opinion = second_opinion_from_env()
    request_ids = [d["request_id"] for d in decisions if d["verdict"] == VERDICT_CLOSE]
    conn = connect_readonly(db_path)
    try:
        results = []
        for request_id in request_ids:
            text = _draft_text(conn, request_id)
            failures = find_failures(conn, request_id, text)
            result = {"request_id": request_id, "passed": not failures, "failures": failures}
            if opinion:
                result = _with_second_opinion(conn, result, text, opinion)
            results.append(result)
        return results
    finally:
        conn.close()
