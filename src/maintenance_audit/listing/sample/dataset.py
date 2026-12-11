"""seed 값 하나로 상품 정보 검수 가짜 자료 전체와 정답표(planted)를 만든다."""

import random

from ...constants import DEMO_AS_OF, LISTING_SEED, REPEAT_REJECT_MIN_COUNT
from .catalog import RULES_NOTE
from .plan import EARLIER_CORRECTION, EXPECTED_FAILURES, FOREIGN_PHRASE, HOLD_BY_ROLE
from .products import (build_categories, build_documents, build_labels, build_products,
                       build_rules, build_specs, build_vendors)
from .reviews import build_drafts, build_records, build_requests, build_supplements
from .sheet import build_sheet

# 원자료 표 차례. 외래 키 때문에 넣는 차례도 이것을 따른다.
SOURCE_TABLES = ("category", "category_rule", "vendor", "product", "product_label", "document",
                 "listing_request", "review_record", "review_correction", "supplement_request",
                 "decision_draft", "listing_sheet_row")
SHEET_CANDIDATE_ROLES = ("approved",)


def _repeat_rejections(specs, records, corrections):
    """정정을 반영한 (공급사, 사유)별 반려 수 가운데 기준 이상인 것."""
    vendor_of_request = {}
    for spec in specs:
        for key in ("earlier_request_id", "latest_request_id"):
            if key in spec:
                vendor_of_request[spec[key]] = spec["vendor_id"]
    corrected = {c["record_id"]: c["new_value"] for c in corrections}
    counts = {}
    for record in records:
        if record["outcome"] == "rejected":
            reason = corrected.get(record["record_id"], record["reason_code"])
            key = (vendor_of_request[record["request_id"]], reason)
            counts[key] = counts.get(key, 0) + 1
    return [{"vendor_id": v, "reason_code": r, "reject_count": n}
            for (v, r), n in sorted(counts.items()) if n >= REPEAT_REJECT_MIN_COUNT]


def _planted(specs, tables, mismatches):
    by_role = {}
    for spec in specs:
        by_role.setdefault(spec["role"], []).append(spec)
    drafted = [s for s in specs if s["role"].startswith(("ok_", "wrong_", "hold_"))]
    corrected_spec = by_role[next(iter(EARLIER_CORRECTION))][0]
    return {
        "seed": LISTING_SEED,
        "as_of": DEMO_AS_OF,
        "rules_note": RULES_NOTE,
        "counts": {name: len(rows) for name, rows in tables.items()},
        "mismatches": sorted(mismatches, key=lambda m: (m["kind"], m["request_id"])),
        "wrong_decisions": sorted(
            ({"request_id": s["latest_request_id"], "kind": s["role"][len("wrong_"):],
              "failures": EXPECTED_FAILURES[s["role"]]}
             for s in drafted if s["role"] in EXPECTED_FAILURES),
            key=lambda w: w["request_id"]),
        "correct_drafts": sorted(s["latest_request_id"] for s in drafted
                                 if s["role"].startswith("ok_")),
        "judge_holds": sorted(({"request_id": s["latest_request_id"],
                                "reason": HOLD_BY_ROLE[s["role"]]}
                               for s in drafted if s["role"] in HOLD_BY_ROLE),
                              key=lambda h: h["request_id"]),
        "repeat_rejections": _repeat_rejections(specs, tables["review_record"],
                                                tables["review_correction"]),
        "corrections": [{"record_id": c["record_id"], "field": c["field"]}
                        for c in tables["review_correction"]],
        "correction_dependent_vendor": corrected_spec["vendor_id"],
        "expired_documents": sorted(s["expired_document_id"] for s in specs
                                    if s.get("expired_document_id")),
        "supplement_waiting": [r["request_id"] for r in tables["supplement_request"]
                               if r["received_at"] is None],
        "foreign_phrase_product": by_role[next(iter(FOREIGN_PHRASE))][0]["product_id"],
    }


def build_dataset(seed=LISTING_SEED):
    """반환: (원자료 표 dict, planted dict)."""
    rng = random.Random(seed)
    specs = build_specs(rng)
    categories, rules, vendors = build_categories(), build_rules(), build_vendors(rng)
    products = build_products(specs, rng)
    labels = build_labels(specs, rng)
    documents = build_documents(specs, rng)
    requests, events = build_requests(specs, rng)
    records, corrections = build_records(events)
    supplements = build_supplements(specs)
    drafts = build_drafts(specs, documents, rng)
    candidates = [s["latest_request_id"] for s in specs if s["role"] in SHEET_CANDIDATE_ROLES]
    sheet, mismatches = build_sheet(requests, products, candidates, rng)
    source = {
        "category": categories, "category_rule": rules, "vendor": vendors, "product": products,
        "product_label": labels, "document": documents, "listing_request": requests,
        "review_record": records, "review_correction": corrections,
        "supplement_request": supplements, "decision_draft": drafts, "listing_sheet_row": sheet,
    }
    return source, _planted(specs, source, mismatches)
