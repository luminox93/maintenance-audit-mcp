"""품목군·검수 규칙표·공급사·상품·표시 사항·증빙 서류를 만든다."""

from ...constants import DATA_START_DATE, DEMO_AS_OF, RULE_KINDS
from ...sample.catalog import at, fmt, shift_date
from .catalog import (CATEGORIES, CATEGORY_RULES, LABEL_VALUES, PRODUCT_NAMES, VENDOR_IDS,
                      base_copy)
from .plan import DEFECT_BY_ROLE, FOREIGN_PHRASE, ROLE_TABLE


def build_specs(rng):
    """역할 표를 섞어 상품 번호 S-0001~를 붙인다. 등록일은 지난 반려가 있으면 이르게 둔다."""
    specs = [{"role": role, "category_id": category, "vendor_id": vendor, "earlier": earlier}
             for role, category, vendor, earlier in ROLE_TABLE]
    rng.shuffle(specs)
    names_left = {category: list(names) for category, names in PRODUCT_NAMES.items()}
    for number, spec in enumerate(specs, 1):
        spec["product_id"] = f"S-{number:04d}"
        spec["product_name"] = names_left[spec["category_id"]].pop(0)
        spec["registered_day"] = rng.randint(0, 12) if spec["earlier"] else rng.randint(0, 40)
    return specs


def build_categories():
    return [{"category_id": c, "category_name": name} for c, name in CATEGORIES.items()]


def build_rules():
    rows = []
    for category in CATEGORIES:
        for kind in RULE_KINDS:
            for value in CATEGORY_RULES[category][kind]:
                rows.append({"rule_id": len(rows) + 1, "category_id": category,
                             "rule_kind": kind, "rule_value": value})
    return rows


def build_vendors(rng):
    return [{"vendor_id": v, "joined_on": shift_date(DATA_START_DATE, -rng.randint(100, 500))}
            for v in VENDOR_IDS]


def _copy_text(spec, rng):
    text = base_copy(spec["product_name"])
    if DEFECT_BY_ROLE.get(spec["role"]) == "banned_phrase":
        banned = CATEGORY_RULES[spec["category_id"]]["banned_phrase"]
        text = f"{text}, {rng.choice(banned)}"
    if spec["role"] in FOREIGN_PHRASE:
        text = f"{text}, {FOREIGN_PHRASE[spec['role']]}"
    return text


def build_products(specs, rng):
    return [{"product_id": s["product_id"], "vendor_id": s["vendor_id"],
             "category_id": s["category_id"], "product_name": s["product_name"],
             "copy_text": _copy_text(s, rng), "registered_at": fmt(at(s["registered_day"], 9))}
            for s in specs]


def build_labels(specs, rng):
    """필수 표시 칸을 모두 채운다. 결함 missing_label이면 제조 국가 말고 한 칸을 뺀다."""
    rows = []
    for spec in specs:
        fields = CATEGORY_RULES[spec["category_id"]]["required_label"]
        dropped = None
        if DEFECT_BY_ROLE.get(spec["role"]) == "missing_label":
            dropped = rng.choice(fields[1:])
        spec["dropped_label"] = dropped
        for field in fields:
            if field != dropped:
                rows.append({"product_id": spec["product_id"], "label_field": field,
                             "label_value": rng.choice(LABEL_VALUES[field])})
    return rows


def build_documents(specs, rng):
    """필수 서류 종류마다 서류 하나. missing_document는 마지막 종류를 빼고,
    expired_document는 한 종류의 유효 기한을 기준일 앞으로 둔다."""
    rows = []
    for spec in specs:
        types = CATEGORY_RULES[spec["category_id"]]["required_document"]
        defect = DEFECT_BY_ROLE.get(spec["role"])
        if defect == "missing_document":
            spec["missing_doc_type"] = types[-1]
            types = types[:-1]
        expired_type = rng.choice(types) if defect == "expired_document" else None
        registered = fmt(at(spec["registered_day"], 9))[:10]
        spec["document_ids"] = []
        spec["documents_by_type"] = {}
        for doc_type in types:
            document_id = f"D-{len(rows) + 1:04d}"
            if doc_type == expired_type:
                valid_until = shift_date(DEMO_AS_OF, -rng.randint(5, 40))
            else:
                valid_until = shift_date(DEMO_AS_OF, rng.randint(30, 400))
            rows.append({"document_id": document_id, "product_id": spec["product_id"],
                         "doc_type": doc_type,
                         "issued_on": shift_date(registered, -rng.randint(30, 300)),
                         "valid_until": valid_until})
            spec["document_ids"].append(document_id)
            spec["documents_by_type"][doc_type] = document_id
        spec["expired_document_id"] = spec["documents_by_type"].get(expired_type)
    return rows
