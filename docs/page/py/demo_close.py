"""닫는 문구 검사(정비 기록): 문구 한 줄을 독립 검사와 같은 함수(find_failures)로 본다."""

from demo_runtime import to_json
from maintenance_audit.constants import CLOSE_TEXT_SEPARATOR, WRONG_CLOSE_TEXT_KINDS
from maintenance_audit.db import connect_readonly, run_sql
from maintenance_audit.pipeline.close_text import expected_fields, find_failures, split_close_text

_DRAFTS_SQL = "SELECT request_id, draft_text FROM close_draft ORDER BY request_id"
_CANDIDATES_SQL = {
    0: "SELECT equipment_id AS value FROM equipment ORDER BY equipment_id",
    2: "SELECT DISTINCT action AS value FROM v_effective_record ORDER BY action",
    3: "SELECT part_id AS value FROM part ORDER BY part_id",
}


def _with_conn(work):
    conn = connect_readonly()
    try:
        return work(conn)
    finally:
        conn.close()


def drafts():
    """초안 목록: 정비 요청 번호와 초안 문구."""
    return to_json(_with_conn(lambda conn: run_sql(conn, _DRAFTS_SQL)))


def candidates():
    """'틀리게 바꿔 보기'가 바꿔 넣을 값 후보: 칸 차례 → 원자료에 있는 값 목록."""
    def work(conn):
        return {str(i): [r["value"] for r in run_sql(conn, sql)] for i, sql in _CANDIDATES_SQL.items()}

    return to_json(_with_conn(work))


def check_text(request_id, text):
    """문구 한 줄을 검사한다. 돌려줌: {request_id, text, passed, failures, fields, expected, field_codes}."""

    def work(conn):
        failures = find_failures(conn, request_id, text)
        return {"request_id": request_id, "text": text, "passed": not failures, "failures": failures,
                "fields": split_close_text(text), "expected": expected_fields(conn, request_id),
                "field_codes": [[code] for code in WRONG_CLOSE_TEXT_KINDS],
                "separator": CLOSE_TEXT_SEPARATOR}

    return to_json(_with_conn(work))
