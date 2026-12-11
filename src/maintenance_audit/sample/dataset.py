"""seed 값 하나로 가짜 자료 전체와 정답표(planted)를 만든다."""

import random

from ..constants import SEED
from .catalog import EQUIPMENT_IDS, fmt, at
from .drafts import build_drafts, build_requests
from .plan import plan_requests
from .records import build_corrections, build_parts_and_movements, build_records
from .sheet import build_sheet

# 원자료(source.json)에 담는 표 차례. 외래 키 때문에 넣는 차례도 이것을 따른다.
SOURCE_TABLES = ("equipment", "maintenance_request", "part", "maintenance_record",
                 "correction", "part_movement", "part_request", "close_draft")
SHEET_COLUMNS = ("row_no", "sheet_date", "equipment_id", "request_id", "symptom", "action",
                 "part_id", "status")


def _equipment(rng):
    return [{"equipment_id": e, "in_service_date": fmt(at(-rng.randint(60, 400), 0))[:10]}
            for e in EQUIPMENT_IDS]


def _record_rows(records):
    return [{"record_id": r["record_id"], "request_id": r["spec"]["request_id"],
             "equipment_id": r["spec"]["equipment_id"], "performed_at": fmt(r["performed"]),
             "action": r["action"], "part_id": r["part_id"]} for r in records]


def _planted(specs, tables, mismatches, wrong, corrections, part_requests):
    by_role = {}
    for spec in specs:
        by_role.setdefault(spec["role"], []).append(spec)
    pairs = {}
    for spec in specs:
        if "pair" in spec and spec["pair"] != "near":
            pairs.setdefault(spec["pair"], []).append(spec["request_id"])
    return {
        "seed": SEED,
        "counts": {name: len(rows) for name, rows in tables.items()},
        "mismatches": sorted(mismatches, key=lambda m: (m["kind"], m["request_id"])),
        "wrong_close_texts": wrong,
        "judge_holds": [
            {"request_id": by_role["hold_recurrence"][0]["request_id"], "reason": "recurrence"},
            {"request_id": by_role["hold_waiting_part"][0]["request_id"],
             "reason": "waiting_part"},
        ],
        "recurrences": [{"first_request_id": first, "next_request_id": second}
                        for first, second in sorted(pairs.values())],
        "corrections": [{"record_id": c["record_id"], "field": c["field"]} for c in corrections],
        "waiting_part_requests": [r["request_no"] for r in part_requests
                                  if r["status"] != "received"],
        "correction_dependent_draft": by_role["correction_dependent"][0]["request_id"],
    }


def build_dataset(seed=SEED):
    """반환: (source 표 dict, 시트 행 목록, planted dict)."""
    rng = random.Random(seed)
    equipment = _equipment(rng)
    specs = plan_requests(rng)
    records = build_records(specs, rng)
    corrections = build_corrections(specs)
    parts, movements, part_requests = build_parts_and_movements(specs, rng)
    requests = build_requests(specs)
    drafts, wrong = build_drafts(specs, rng)
    sheet, mismatches = build_sheet(records, corrections, rng)
    source = {
        "equipment": equipment, "maintenance_request": requests, "part": parts,
        "maintenance_record": _record_rows(records), "correction": corrections,
        "part_movement": movements, "part_request": part_requests, "close_draft": drafts,
    }
    tables = {**source, "sheet_row": sheet}
    planted = _planted(specs, tables, mismatches, wrong, corrections, part_requests)
    return source, sheet, planted
