"""정비 요청 행과 닫는 문구 초안을 만든다. 틀린 초안 5종을 여기서 심는다."""

from datetime import timedelta

from ..constants import SYMPTOMS, format_close_text
from .catalog import EQUIPMENT_IDS, NO_PART_ACTIONS, PART_NAMES, fmt, shift_date
from .records import effective_main


def build_requests(specs):
    """닫힌 요청의 닫는 문구는 닫을 때 적힌 값(정정 전 기록)으로 둔다."""
    rows = []
    for spec in specs:
        closed = spec["status"] == "closed"
        main = spec["main_record"]
        close_text = format_close_text(
            spec["equipment_id"], spec["symptom"], main["action"], main["part_id"],
            fmt(main["performed"])[:10]) if closed else None
        closed_at = fmt(spec["performed"] + timedelta(hours=2)) if closed else None
        rows.append({"request_id": spec["request_id"], "equipment_id": spec["equipment_id"],
                     "opened_at": fmt(spec["opened"]), "symptom": spec["symptom"],
                     "status": spec["status"], "closed_at": closed_at,
                     "close_text": close_text})
    return rows


def _fields(spec):
    action, part_id, performed = effective_main(spec)
    return [spec["equipment_id"], spec["symptom"], action, part_id, fmt(performed)[:10]]


def _break(fields, kind, rng):
    """틀림 한 가지만 넣는다. 나머지 네 칸은 맞는 값 그대로다."""
    equipment_id, symptom, action, part_id, day = fields
    if kind == "wrong_equipment":
        fields[0] = rng.choice([e for e in EQUIPMENT_IDS if e != equipment_id])
    elif kind == "wrong_symptom":
        fields[1] = rng.choice([s for s in SYMPTOMS if s != symptom])
    elif kind == "wrong_action":
        fields[2] = next(a for a in NO_PART_ACTIONS[symptom] if a != action)
    elif kind == "wrong_part":
        fields[3] = rng.choice([p for p in PART_NAMES if p != part_id])
    elif kind == "wrong_date":
        fields[4] = shift_date(day, -1)
    return fields


def build_drafts(specs, rng):
    drafts, wrong = [], []
    for spec in specs:
        if not spec.get("draft"):
            continue
        fields = _fields(spec)
        if spec["role"].startswith("wrong_"):
            fields = _break(fields, spec["role"], rng)
            wrong.append({"request_id": spec["request_id"], "kind": spec["role"]})
        drafts.append({"request_id": spec["request_id"], "draft_text": format_close_text(*fields),
                       "drafted_at": fmt(spec["performed"] + timedelta(hours=3))})
    return drafts, wrong
