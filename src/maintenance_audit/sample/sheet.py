"""정비 시트 60행을 만든다. 어긋남 4종 × 2곳을 심는다.

시트 행 하나 = 정비 기록 하나. 정비 요청 2건은 시트에 아예 적지 않고(missing_in_sheet),
요청 번호를 잘못 적은 행 2개를 더한다(unknown_request).
"""

from .catalog import EQUIPMENT_IDS, fmt

UNKNOWN_REQUEST_IDS = ("T-0047", "T-0058")
MISMATCH_SOURCE_ROLES = ("filler_closed", "received_part")


def _effective_values(row, corrections):
    values = {"action": row["action"], "part_id": row["part_id"],
              "performed_at": fmt(row["performed"])}
    for item in corrections:
        if item["record_id"] == row["record_id"]:
            values[item["field"]] = item["new_value"]
    return values


def _sheet_row(record, corrections, request_id=None):
    spec = record["spec"]
    values = _effective_values(record, corrections)
    return {"sheet_date": values["performed_at"][:10], "equipment_id": spec["equipment_id"],
            "request_id": request_id or spec["request_id"], "symptom": spec["symptom"],
            "action": values["action"], "part_id": values["part_id"],
            "status": spec["status"]}


def build_sheet(records, corrections, rng):
    rows = [_sheet_row(r, corrections) for r in records if not r["spec"].get("missing_in_sheet")]
    planted = []
    for request_id, source in zip(UNKNOWN_REQUEST_IDS, rng.sample(records, 2)):
        row = _sheet_row(source, corrections, request_id)
        rows.append(row)
        planted.append(("unknown_request", row))
    candidates = [r for r in rows if r["request_id"] not in UNKNOWN_REQUEST_IDS
                  and _role_of(records, r["request_id"]) in MISMATCH_SOURCE_ROLES]
    chosen = _distinct_requests(rng.sample(candidates, len(candidates)), 4)
    for row in chosen[:2]:
        row["equipment_id"] = rng.choice([e for e in EQUIPMENT_IDS if e != row["equipment_id"]])
        planted.append(("equipment_mismatch", row))
    for row in chosen[2:]:
        row["status"] = "open"  # 닫힌 요청인데 시트에는 열림으로 남음
        planted.append(("status_mismatch", row))
    rows.sort(key=lambda r: (r["sheet_date"], r["equipment_id"], r["request_id"]))
    for number, row in enumerate(rows, 1):
        row["row_no"] = number
    mismatches = [{"kind": kind, "row_no": row["row_no"], "request_id": row["request_id"]}
                  for kind, row in planted]
    for record in records:
        spec = record["spec"]
        if spec.get("missing_in_sheet") and record.get("main"):
            mismatches.append({"kind": "missing_in_sheet", "row_no": None,
                               "request_id": spec["request_id"]})
    return rows, mismatches


def _role_of(records, request_id):
    return next(r["spec"]["role"] for r in records if r["spec"]["request_id"] == request_id)


def _distinct_requests(rows, count):
    seen, picked = set(), []
    for row in rows:
        if row["request_id"] not in seen:
            seen.add(row["request_id"])
            picked.append(row)
        if len(picked) == count:
            break
    return picked
