"""검수 요청·검수 기록(불변)·정정·보완 서류 요청·판정 문구 초안을 만든다."""

from datetime import timedelta

from ...sample.catalog import at, fmt
from ..decision_text import format_decision_text
from .plan import (DEFECT_BY_ROLE, DRAFT_BY_ROLE, EARLIER_CORRECTION, LATEST_CORRECTION,
                   latest_status)

NOTES = {"approved": "검수 통과", "rejected": "반려 사유 안내",
         "supplement_requested": "보완 서류 요청"}
CORRECTION_REASON = "사유 코드 잘못 입력"


def _moment(rng, day):
    return at(day, rng.randint(9, 17), rng.randint(0, 59))


def _plan_times(spec, rng):
    """요청·검수 일시를 정한다. 대기 요청은 기준일 직전 열흘 안에 들어온다."""
    if spec["earlier"]:
        requested = spec["registered_day"] + rng.randint(1, 4)
        reviewed = requested + rng.randint(1, 3)
        spec["earlier_times"] = (_moment(rng, requested), _moment(rng, reviewed))
        base = reviewed + rng.randint(3, 8)
    else:
        base = spec["registered_day"] + rng.randint(1, 5)
    if latest_status(spec["role"]) == "pending":
        spec["latest_requested"] = _moment(rng, rng.randint(74, 83))
        if spec["role"] == "hold_supplement_pending":
            spec["supplement"] = (spec["latest_requested"] + timedelta(days=1), None)
        return
    spec["latest_requested"] = _moment(rng, base)
    spec["latest_reviewed"] = _moment(rng, base + rng.randint(1, 4))
    if spec["role"] == "approved_supplemented":
        asked = spec["latest_requested"] + timedelta(days=1)
        received = asked + timedelta(days=rng.randint(2, 5))
        spec["supplement"] = (asked, received)
        spec["latest_reviewed"] = received + timedelta(days=1)


def _text(spec, verdict, reason_code, category_id=None, document_ids=None):
    return format_decision_text(spec["product_id"], category_id or spec["category_id"], verdict,
                                reason_code,
                                spec["document_ids"] if document_ids is None else document_ids)


def build_requests(specs, rng):
    """요청 행 목록과 요청별 검수 사건(나중에 기록 번호를 붙임)을 돌려준다."""
    for spec in specs:
        _plan_times(spec, rng)
    entries = []
    for spec in specs:
        if spec["earlier"]:
            entries.append((spec["earlier_times"][0], spec, "earlier"))
        entries.append((spec["latest_requested"], spec, "latest"))
    entries.sort(key=lambda e: (e[0], e[1]["product_id"]))
    requests, events = [], []
    for number, (requested, spec, which) in enumerate(entries, 1):
        request_id = f"L-{number:04d}"
        spec[f"{which}_request_id"] = request_id
        row = {"request_id": request_id, "product_id": spec["product_id"],
               "requested_at": fmt(requested), "status": "pending",
               "decided_at": None, "decision_text": None}
        events += _events(spec, which, request_id, row)
        requests.append(row)
    return requests, events


def _events(spec, which, request_id, row):
    """검수 사건: (검수 일시, 요청 번호, 결과, 처음 적은 사유, 정정 (처음, 정정) 또는 None)."""
    role = spec["role"]
    if which == "earlier":
        reviewed = spec["earlier_times"][1]
        correction = EARLIER_CORRECTION.get(role)
        row.update(status="rejected", decided_at=fmt(reviewed),
                   decision_text=_text(spec, "reject", spec["earlier"]))
        return [(reviewed, request_id, "rejected", spec["earlier"], correction)]
    events = []
    if "supplement" in spec:
        events.append((spec["supplement"][0], request_id, "supplement_requested", None, None))
    status = latest_status(role)
    if status == "pending":
        return events
    reviewed = spec["latest_reviewed"]
    correction = LATEST_CORRECTION.get(role)
    reason = correction[0] if correction else (DEFECT_BY_ROLE.get(role) if status == "rejected"
                                                else None)
    verdict = "approve" if status == "approved" else "reject"
    row.update(status=status, decided_at=fmt(reviewed), decision_text=_text(spec, verdict, reason))
    events.append((reviewed, request_id, status, reason, correction))
    return events


def build_records(events):
    """검수 기록과 정정 기록. 기록 번호는 검수 일시 차례다."""
    records, corrections = [], []
    for record_id, (reviewed, request_id, outcome, reason, correction) in enumerate(
            sorted(events, key=lambda e: (e[0], e[1])), 1):
        records.append({"record_id": record_id, "request_id": request_id,
                        "reviewed_at": fmt(reviewed), "outcome": outcome, "reason_code": reason,
                        "note": NOTES[outcome]})
        if correction:
            corrections.append({"correction_id": len(corrections) + 1, "record_id": record_id,
                                "field": "reason_code", "old_value": correction[0],
                                "new_value": correction[1], "reason": CORRECTION_REASON,
                                "corrected_at": fmt(reviewed + timedelta(days=1))})
    return records, corrections


def build_supplements(specs):
    rows = []
    for spec in sorted((s for s in specs if "supplement" in s), key=lambda s: s["supplement"][0]):
        asked, received = spec["supplement"]
        doc_type = spec.get("missing_doc_type") or next(iter(spec["documents_by_type"]))
        rows.append({"supplement_id": len(rows) + 1, "request_id": spec["latest_request_id"],
                     "doc_type": doc_type, "requested_at": fmt(asked),
                     "received_at": fmt(received) if received else None})
    return rows


def _foreign_document(spec, documents):
    """같은 종류의 다른 상품 서류(번호가 가장 앞선 것)."""
    doc_type = next(iter(spec["documents_by_type"]))
    return next(d["document_id"] for d in documents
                if d["doc_type"] == doc_type and d["product_id"] != spec["product_id"])


def build_drafts(specs, documents, rng):
    rows = []
    for spec in specs:
        if spec["role"] not in DRAFT_BY_ROLE:
            continue
        verdict, reason, category = DRAFT_BY_ROLE[spec["role"]]
        document_ids = list(spec["document_ids"])
        if spec["role"] == "wrong_other_product_document":
            document_ids[0] = _foreign_document(spec, documents)
        rows.append({"request_id": spec["latest_request_id"],
                     "draft_text": _text(spec, verdict, reason, category, document_ids),
                     "drafted_at": fmt(at(rng.randint(86, 88), rng.randint(9, 17)))})
    return sorted(rows, key=lambda r: r["request_id"])
