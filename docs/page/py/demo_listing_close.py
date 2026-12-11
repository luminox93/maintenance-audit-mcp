"""판정 문구 검사(상품 정보 검수): 문구 한 줄을 독립 검사와 같은 함수(find_failures)로 본다.

맞는 값은 검사 규칙 모듈의 product_facts·actual_defects로 원자료에서 읽어 만든다.
결함이 없으면 승인, 있으면 첫 결함을 사유로 반려하고, 그 상품의 유효한 서류 번호를 적는다.
"""

from demo_runtime import to_json
from maintenance_audit.constants import (CLOSE_TEXT_SEPARATOR, DECISION_LABELS, DEMO_AS_OF,
                                         REJECT_REASONS, VERDICT_APPROVE, VERDICT_REJECT)
from maintenance_audit.db import run_sql
from maintenance_audit.listing.db import connect_listing_readonly
from maintenance_audit.listing.decision_text import format_decision_text
from maintenance_audit.listing.pipeline.rules import actual_defects, find_failures, product_facts

# 화면에서 칸을 붉게 표시할 때만 쓴다(판정에는 쓰지 않음). 칸 차례 = 문구 칸 차례.
# malformed_text(문구 꼴·상품 번호)는 한 칸에 묶지 않는다. 화면은 문구 전체의 까닭으로 보인다.
FIELD_CODES = (
    (),
    ("wrong_category",),
    ("missing_document", "expired_document", "missing_label", "banned_phrase"),
    ("reason_mismatch",),
    ("other_product_document", "expired_document"),
)
_DRAFTS_SQL = "SELECT request_id, draft_text FROM decision_draft ORDER BY request_id"
_CANDIDATES_SQL = {
    0: "SELECT product_id AS value FROM product ORDER BY product_id",
    1: "SELECT category_id AS value FROM category ORDER BY category_id",
}


def _with_conn(work):
    conn = connect_listing_readonly()
    try:
        return work(conn)
    finally:
        conn.close()


def _expected(conn, request_id, as_of):
    facts = product_facts(conn, request_id)
    if facts is None:
        return None
    defects = actual_defects(facts, as_of)
    reason = next((code for code in REJECT_REASONS if code in defects), None)
    documents = sorted(d["document_id"] for d in facts["documents"].values()
                       if d["product_id"] == facts["product_id"] and d["valid_until"] >= as_of)
    verdict = VERDICT_REJECT if reason else VERDICT_APPROVE
    text = format_decision_text(facts["product_id"], facts["category_id"], verdict, reason, documents)
    return text.split(CLOSE_TEXT_SEPARATOR)


def drafts():
    """초안 목록: 검수 요청 번호와 판정 문구 초안."""
    return to_json(_with_conn(lambda conn: run_sql(conn, _DRAFTS_SQL)))


def candidates():
    """'틀리게 바꿔 보기'가 바꿔 넣을 값 후보: 칸 차례 → 원자료에 있는 값 목록."""
    def work(conn):
        out = {str(i): [r["value"] for r in run_sql(conn, sql)] for i, sql in _CANDIDATES_SQL.items()}
        out["2"] = list(DECISION_LABELS.values())
        return out

    return to_json(_with_conn(work))


def check_text(request_id, text):
    """문구 한 줄을 검사한다. 돌려줌: {request_id, text, passed, failures, fields, expected, field_codes}."""

    def work(conn):
        failures = find_failures(conn, request_id, text, DEMO_AS_OF)
        fields = text.split(CLOSE_TEXT_SEPARATOR)
        return {"request_id": request_id, "text": text, "passed": not failures, "failures": failures,
                "fields": fields if len(fields) == len(FIELD_CODES) else None,
                "expected": _expected(conn, request_id, DEMO_AS_OF),
                "field_codes": [list(codes) for codes in FIELD_CODES],
                "separator": CLOSE_TEXT_SEPARATOR}

    return to_json(_with_conn(work))
