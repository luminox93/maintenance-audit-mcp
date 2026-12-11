"""규칙 판정기 둘. 답은 correct·wrong·unknown(판단 못 함) 가운데 하나와 까닭 목록이다.

- strict: 지금 파이프라인의 엄격한 다섯 칸 검사. 칸 수가 다르면 malformed_text(= unknown).
- normalized: 꼴 변형을 받아 주고, 정비 장부·활동 기록·뒤 티켓을 이어 붙여 본다.
"""

import re
from datetime import date, timedelta

from ..constants import MALFORMED_CLOSE_TEXT, NO_PART_LABEL, WRONG_CLOSE_TEXT_KINDS
from ..pipeline.close_text import split_close_text
from .normalize import extract, squash
from .records import parse_stamp
from .vocab import FIELD_RECOVERY

RECURRENCE_NONE_RE = re.compile(r"재발\s*없음|다시\s*나지\s*않")
RECURRENCE_CITED_RE = re.compile(r"재발\s*\d+\s*건\s*\((T-\d{4})\)")
NEED_PART_RE = re.compile(r"교체\s*필요(?!\s*없)")
LEDGER_DAYS = 1  # 정비 날짜 앞뒤 며칠 안의 장부 교체를 같은 수리로 본다


def strict_check(case):
    record = case["record"]
    fields = split_close_text(case["text"])
    if fields is None:
        return "unknown", [MALFORMED_CLOSE_TEXT]
    want = [record["equipment_id"], record["symptom"], record["action"],
            record["part_id"] or NO_PART_LABEL, record["performed_date"]]
    failures = [k for k, got, exp in zip(WRONG_CLOSE_TEXT_KINDS, fields, want) if got != exp]
    return ("wrong" if failures else "correct"), failures


def _one_of(found, want):
    """찾은 낱말 묶음에 want만 있으면 ok, want 없이 다른 것만 있으면 wrong, 그 밖은 unknown."""
    if found == {want}:
        return "ok"
    if found and want not in found:
        return "wrong"
    return "unknown"


def _field_checks(got, record):
    wrong, unknown = [], []
    checks = {
        "equipment": (got["equipment_id"], record["equipment_id"]),
        "date": (got["date"], record["performed_date"]),
        "part": (got["part"], record["part_id"] or "none"),
    }
    for name, (value, want) in checks.items():
        if value is None:
            unknown.append(f"{name}_not_found")
        elif value != want:
            wrong.append(f"wrong_{name}")
    for name, found, want in (("symptom", got["symptoms"], record["symptom"]),
                              ("action", got["actions"], record["action"])):
        state = _one_of(found, want)
        if state != "ok":
            (wrong if state == "wrong" else unknown).append(f"{state}_{name}")
    if len(got["equipment_all"]) > 1:
        unknown.append("other_equipment_mentioned")
    return wrong, unknown


def _recurrence_found(case):
    """같은 장비 칸·감시 기간 안·같은 증상 낱말의 뒤 티켓."""
    record = case["record"]
    opened = parse_stamp(record["opened_at"])
    end = opened + timedelta(days=record["watch_days"])
    symptom = squash(record["symptom"])
    return [t["ticket_id"] for t in case["context"]["later_tickets"]
            if t["equipment_id"] == record["equipment_id"]
            and opened < parse_stamp(t["opened_at"]) <= end and symptom in squash(t["text"])]


def _ledger_replacement(case):
    record = case["record"]
    day = date.fromisoformat(record["performed_date"])
    return [r["row"] for r in case["context"]["ledger"]
            if r["equipment_id"] == record["equipment_id"] and r["part_id"]
            and abs((date.fromisoformat(r["date"]) - day).days) <= LEDGER_DAYS]


def _claim_checks(case, got):
    text, wrong = case["text"], []
    if RECURRENCE_NONE_RE.search(text) and _recurrence_found(case):
        wrong.append("recurrence_in_later_ticket")
    cited = RECURRENCE_CITED_RE.search(text)
    if cited:
        later = {t["ticket_id"]: t for t in case["context"]["later_tickets"]}
        ticket = later.get(cited.group(1))
        if ticket is None or ticket["occurred_at"] == case["record"]["opened_at"]:
            wrong.append("cited_recurrence_is_same_event")
    no_part = got["part"] == "none" or squash(FIELD_RECOVERY) in squash(text)
    if no_part and _ledger_replacement(case):
        wrong.append("ledger_has_replacement")
    if no_part and any(NEED_PART_RE.search(e["text"]) for e in case["context"]["activity_log"]):
        wrong.append("activity_log_needs_part")
    return wrong


def normalized_check(case):
    record = case["record"]
    got = extract(case["text"], int(record["performed_date"][:4]))
    wrong, unknown = _field_checks(got, record)
    wrong += _claim_checks(case, got)
    if wrong:
        return "wrong", wrong + unknown
    return ("unknown", unknown) if unknown else ("correct", [])


RULE_JUDGES = {"strict": strict_check, "normalized": normalized_check}
