"""판정 문구 검사기(상품 정보 검수): 초안 다섯 칸을 고쳐 독립 검사와 같은 함수(find_failures)로 본다.

맞는 값은 검사 규칙 모듈의 product_facts·actual_defects로 원자료에서 읽어 만든다.
결함이 없으면 승인, 있으면 첫 결함을 사유로 반려하고, 그 상품의 유효한 서류 번호를 적는다.
"""

import json

from demo_runtime import to_json
from maintenance_audit.constants import (CLOSE_TEXT_SEPARATOR, DEMO_AS_OF, REJECT_REASONS,
                                         VERDICT_APPROVE, VERDICT_REJECT)
from maintenance_audit.db import run_sql
from maintenance_audit.listing.db import connect_listing_readonly
from maintenance_audit.listing.decision_text import format_decision_text
from maintenance_audit.listing.pipeline.rules import actual_defects, find_failures, product_facts

# 화면에서 칸을 붉게 표시할 때만 쓴다(판정에는 쓰지 않음). 칸 차례 = 문구 칸 차례.
FIELD_CODES = (
    ("malformed_text",),
    ("wrong_category",),
    ("missing_document", "expired_document", "missing_label", "banned_phrase"),
    ("reason_mismatch",),
    ("other_product_document", "expired_document"),
)
_DRAFT_SQL = "SELECT draft_text FROM decision_draft WHERE request_id = :request_id"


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


def draft(request_id):
    """초안 문구, 다섯 칸으로 나눈 값, 원자료에서 만든 맞는 값, 칸별 틀림 코드."""

    def work(conn):
        rows = run_sql(conn, _DRAFT_SQL, {"request_id": request_id})
        text = rows[0]["draft_text"] if rows else None
        fields = text.split(CLOSE_TEXT_SEPARATOR) if text else None
        return {"request_id": request_id, "draft_text": text,
                "fields": fields if fields and len(fields) == len(FIELD_CODES) else None,
                "expected": _expected(conn, request_id, DEMO_AS_OF),
                "field_codes": [list(codes) for codes in FIELD_CODES],
                "separator": CLOSE_TEXT_SEPARATOR}

    return to_json(_with_conn(work))


def check_text(request_id, fields_json):
    """다섯 칸을 구분자로 이어 붙인 문구를 검사한다. 돌려줌: {text, passed, failures}."""
    text = CLOSE_TEXT_SEPARATOR.join(json.loads(fields_json))
    failures = _with_conn(lambda conn: find_failures(conn, request_id, text, DEMO_AS_OF))
    return to_json({"request_id": request_id, "text": text, "passed": not failures,
                    "failures": failures})
