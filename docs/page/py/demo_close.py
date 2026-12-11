"""닫는 문구 검사기: 초안 다섯 칸을 고쳐 독립 검사와 같은 함수(find_failures)로 본다."""

import json

from demo_runtime import to_json
from maintenance_audit.constants import CLOSE_TEXT_SEPARATOR, WRONG_CLOSE_TEXT_KINDS
from maintenance_audit.db import connect_readonly, run_sql
from maintenance_audit.pipeline.close_text import expected_fields, find_failures, split_close_text

_DRAFTS_SQL = """
SELECT d.request_id, d.draft_text, r.equipment_id, r.symptom
FROM close_draft AS d JOIN maintenance_request AS r ON r.request_id = d.request_id
ORDER BY d.request_id
"""


def _with_conn(work):
    conn = connect_readonly()
    try:
        return work(conn)
    finally:
        conn.close()


def drafts():
    return to_json(_with_conn(lambda conn: run_sql(conn, _DRAFTS_SQL)))


def draft(request_id):
    """초안 문구, 다섯 칸으로 나눈 값, 원자료에서 읽은 맞는 값, 칸별 틀림 코드."""

    def work(conn):
        rows = run_sql(conn, "SELECT draft_text FROM close_draft WHERE request_id = :request_id",
                       {"request_id": request_id})
        text = rows[0]["draft_text"] if rows else None
        return {"request_id": request_id, "draft_text": text,
                "fields": split_close_text(text), "expected": expected_fields(conn, request_id),
                "field_codes": list(WRONG_CLOSE_TEXT_KINDS), "separator": CLOSE_TEXT_SEPARATOR}

    return to_json(_with_conn(work))


def check_text(request_id, fields_json):
    """다섯 칸을 구분자로 이어 붙인 문구를 검사한다. 돌려줌: {text, passed, failures}."""
    text = CLOSE_TEXT_SEPARATOR.join(json.loads(fields_json))
    failures = _with_conn(lambda conn: find_failures(conn, request_id, text))
    return to_json({"request_id": request_id, "text": text, "passed": not failures,
                    "failures": failures})
