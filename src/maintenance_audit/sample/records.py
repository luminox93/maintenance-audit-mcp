"""정비 기록·정정 기록·부품 이동·부품 신청을 만든다."""

from datetime import timedelta

from ..constants import MOUNTED_LOCATION, STORAGE_LOCATIONS, WORKBENCH_LOCATIONS
from .catalog import (NO_PART_ACTIONS, PART_NAMES, START, first_check_action, fmt,
                      replace_action)

TWO_RECORD_REQUESTS = 20
MISSING_IN_SHEET_ROLE = "filler_closed"
MISSING_IN_SHEET_COUNT = 2


def _main_action(spec):
    if "part" in spec:
        return replace_action(spec["part"])
    return NO_PART_ACTIONS[spec["symptom"]][0]


def build_records(specs, rng):
    """요청마다 정비 기록 1~2행. 마지막 행이 주된 조치다."""
    fillers = [s for s in specs if s["role"] == MISSING_IN_SHEET_ROLE]
    for spec in rng.sample(fillers, MISSING_IN_SHEET_COUNT):
        spec["missing_in_sheet"] = True
    eligible = [s for s in specs if not s.get("missing_in_sheet")]
    two = {id(s) for s in rng.sample(eligible, TWO_RECORD_REQUESTS)}
    rows = []
    for spec in specs:
        if id(spec) in two:
            rows.append({"spec": spec, "performed": spec["opened"] + timedelta(hours=1),
                         "action": first_check_action(spec["symptom"]), "part_id": None})
        typo_day = spec.get("typo_performed_day")
        performed = spec["performed"]
        original = performed if typo_day is None else \
            START + timedelta(days=typo_day, hours=performed.hour, minutes=performed.minute)
        main = {"spec": spec, "performed": original, "action": _main_action(spec),
                "part_id": spec.get("original_part", spec.get("part")), "main": True}
        rows.append(main)
        spec["main_record"] = main
    rows.sort(key=lambda row: (row["performed"], row["spec"]["request_id"]))
    for record_id, row in enumerate(rows, start=1):
        row["record_id"] = record_id
    return rows


def build_corrections(specs):
    """정정 3건: 정비 일시(재발 판정용), 부품(초안 판정용), 조치."""
    corrections = []
    for spec in specs:
        main = spec["main_record"]
        if "typo_performed_day" in spec:
            corrections.append((main, "performed_at", fmt(main["performed"]),
                                fmt(spec["performed"]), "정비 날짜를 잘못 적음",
                                spec["performed"] + timedelta(days=6)))
        elif "original_part" in spec:
            corrections.append((main, "part_id", spec["original_part"], spec["part"],
                                "부품 번호를 잘못 적음", spec["performed"] + timedelta(hours=2)))
        elif spec["role"] == "action_corrected":
            first, second = NO_PART_ACTIONS[spec["symptom"]]
            corrections.append((main, "action", first, second, "조치 이름을 잘못 적음",
                                spec["performed"] + timedelta(days=3)))
    corrections.sort(key=lambda item: item[5])
    return [{"correction_id": number, "record_id": main["record_id"], "field": field,
             "old_value": old, "new_value": new, "reason": reason, "corrected_at": fmt(when)}
            for number, (main, field, old, new, reason, when) in enumerate(corrections, 1)]


def effective_main(spec):
    """정정을 반영한 마지막 정비 기록 값(조치, 부품, 일시)."""
    action = spec["main_record"]["action"]
    if spec["role"] == "action_corrected":
        action = NO_PART_ACTIONS[spec["symptom"]][1]
    return action, spec.get("part"), spec["performed"]


def build_parts_and_movements(specs, rng):
    movements = []

    def move(part_id, source, target, equipment_id, when):
        movements.append({"part_id": part_id, "from_location": source, "to_location": target,
                          "equipment_id": equipment_id, "moved_at": when})

    stock = {}
    for index, part_id in enumerate(PART_NAMES):
        stock[part_id] = rng.choice(STORAGE_LOCATIONS)
        move(part_id, None, stock[part_id], None, START + timedelta(hours=8, minutes=index))
    part_requests = []
    for spec in specs:
        part_id = spec.get("part")
        if spec["role"] == "received_part":
            requested = spec["opened"] + timedelta(hours=1)
            bench = rng.choice(WORKBENCH_LOCATIONS)
            move(part_id, stock[part_id], bench, None, requested + timedelta(hours=23))
            move(part_id, bench, MOUNTED_LOCATION, spec["equipment_id"], spec["performed"])
            part_requests.append((part_id, spec, requested, "received", spec["performed"]))
        elif spec["role"] in ("direct_mount", "correction_dependent"):
            move(part_id, stock[part_id], MOUNTED_LOCATION, spec["equipment_id"],
                 spec["performed"])
        if "waiting" in spec:
            waiting_id, status = spec["waiting"]
            requested = spec["opened"] + timedelta(hours=1)
            if status == "shipped":
                move(waiting_id, stock[waiting_id], rng.choice(WORKBENCH_LOCATIONS), None,
                     requested + timedelta(hours=23))
            part_requests.append((waiting_id, spec, requested, status, None))
    movements.sort(key=lambda row: (row["moved_at"], row["part_id"]))
    for number, row in enumerate(movements, 1):
        row["movement_id"] = number
        row["moved_at"] = fmt(row["moved_at"])
    part_requests.sort(key=lambda item: item[2])
    requests = [{"request_no": f"PR-{number:04d}", "part_id": part_id,
                 "request_id": spec["request_id"], "requested_at": fmt(requested),
                 "status": status, "received_at": fmt(received) if received else None}
                for number, (part_id, spec, requested, status, received)
                in enumerate(part_requests, 1)]
    parts = [{"part_id": pid, "part_name": name} for pid, name in PART_NAMES.items()]
    return parts, movements, requests
