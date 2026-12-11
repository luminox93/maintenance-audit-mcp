"""검사 규칙: 판정 문구를 나누고, 상품·규칙표·서류 원자료를 다시 읽어 견준다.

규칙표는 문구에 적힌 품목군이 아니라 상품 원자료의 품목군으로 고른다.
"""

from ...constants import LISTING_FAILURE_KINDS, MALFORMED_CLOSE_TEXT, VERDICT_APPROVE
from ...db import run_sql
from ..decision_text import parse_decision_text

_PRODUCT_SQL = """
SELECT p.product_id, p.category_id, p.copy_text
FROM listing_request AS q JOIN product AS p ON p.product_id = q.product_id
WHERE q.request_id = :request_id
"""
_RULES_SQL = "SELECT rule_kind, rule_value FROM category_rule WHERE category_id = :category_id"
_LABELS_SQL = "SELECT label_field FROM product_label WHERE product_id = :product_id"
_DOCUMENTS_SQL = "SELECT document_id, product_id, doc_type, valid_until FROM document"


def product_facts(conn, request_id):
    """요청의 상품·진짜 품목군 규칙·표시 칸·서류를 원자료에서 읽는다. 요청이 없으면 None."""
    rows = run_sql(conn, _PRODUCT_SQL, {"request_id": request_id})
    if not rows:
        return None
    product = rows[0]
    rules = {}
    for rule in run_sql(conn, _RULES_SQL, {"category_id": product["category_id"]}):
        rules.setdefault(rule["rule_kind"], []).append(rule["rule_value"])
    labels = {r["label_field"] for r in run_sql(conn, _LABELS_SQL,
                                                {"product_id": product["product_id"]})}
    documents = {d["document_id"]: d for d in run_sql(conn, _DOCUMENTS_SQL)}
    return {**product, "rules": rules, "labels": labels, "documents": documents}


def actual_defects(facts, as_of):
    """기준일에 상품이 가진 결함 코드 집합."""
    defects = set()
    own = [d for d in facts["documents"].values() if d["product_id"] == facts["product_id"]]
    for doc_type in facts["rules"].get("required_document", []):
        typed = [d for d in own if d["doc_type"] == doc_type]
        if not typed:
            defects.add("missing_document")
        elif all(d["valid_until"] < as_of for d in typed):
            defects.add("expired_document")
    if set(facts["rules"].get("required_label", [])) - facts["labels"]:
        defects.add("missing_label")
    if any(phrase in facts["copy_text"] for phrase in facts["rules"].get("banned_phrase", [])):
        defects.add("banned_phrase")
    return defects


def _cited_failures(facts, parsed, as_of):
    failures = set()
    for document_id in parsed.document_ids:
        document = facts["documents"].get(document_id)
        if document is None or document["product_id"] != facts["product_id"]:
            failures.add("other_product_document")
        elif parsed.verdict == VERDICT_APPROVE and document["valid_until"] < as_of:
            failures.add("expired_document")
    return failures


def find_failures(conn, request_id, text, as_of):
    """틀린 곳마다 실패 코드를 LISTING_FAILURE_KINDS 차례로 돌려준다. 빈 목록이면 맞는 판정이다."""
    parsed = parse_decision_text(text)
    facts = product_facts(conn, request_id)
    if parsed is None or facts is None or parsed.product_id != facts["product_id"]:
        return [MALFORMED_CLOSE_TEXT]
    failures = _cited_failures(facts, parsed, as_of)
    if parsed.category_id != facts["category_id"]:
        failures.add("wrong_category")
    defects = actual_defects(facts, as_of)
    if parsed.verdict == VERDICT_APPROVE:
        failures |= defects
    elif parsed.reason_code not in defects:
        failures.add("reason_mismatch")
    return [kind for kind in LISTING_FAILURE_KINDS if kind in failures]
