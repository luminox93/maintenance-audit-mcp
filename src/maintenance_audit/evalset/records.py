"""건 하나의 원자료: 티켓 칸(record)과 다른 자료(context: 뒤 티켓·정비 장부·활동 기록·인수인계 글)."""

from datetime import date, datetime, timedelta

from ..constants import EVAL_WATCH_DAYS
from .vocab import (ALL_SYMPTOMS, EQUIPMENT_IDS, FIELD_RECOVERY, NEUTRAL_LOG_LINES,
                    PARTS_BY_NAME, SYMPTOM_ACTIONS, SYMPTOM_PARTS)

FIRST_DAY = date(2025, 1, 6)
DAY_SPAN = 320
TICKET_CODE_OFFSET_HOURS = 9  # 티켓번호 날짜 부분은 다른 시간대(현지 - 9시간) 기준


class Ids:
    """티켓번호·장부 행 번호를 묶음 전체에서 겹치지 않게 낸다."""

    def __init__(self):
        self.ticket = 0
        self.row = 0

    def next_ticket(self):
        self.ticket += 1
        return f"T-{self.ticket:04d}"

    def next_row(self):
        self.row += 1
        return self.row


def stamp(moment):
    return moment.strftime("%Y-%m-%dT%H:%M")


def parse_stamp(text):
    return datetime.fromisoformat(text)


def pick_action(rng, symptom, with_part):
    """(조치, 부품 번호 또는 None)."""
    if with_part:
        name = rng.choice(SYMPTOM_PARTS[symptom])
        return f"{name} 교체", rng.choice(PARTS_BY_NAME[name])
    return rng.choice(SYMPTOM_ACTIONS[symptom] + (FIELD_RECOVERY,)), None


def base_record(rng, ids, symptom=None, with_part=None, hour=None):
    symptom = symptom or rng.choice(ALL_SYMPTOMS)
    with_part = rng.random() < 0.5 if with_part is None else with_part
    opened = datetime.combine(FIRST_DAY + timedelta(days=rng.randrange(DAY_SPAN)),
                              datetime.min.time()) + timedelta(
        hours=rng.randrange(24) if hour is None else hour, minutes=rng.randrange(60))
    action, part_id = pick_action(rng, symptom, with_part)
    return {
        "ticket_id": ids.next_ticket(), "equipment_id": rng.choice(EQUIPMENT_IDS),
        "symptom": symptom, "detail": f"{symptom} 알림 뒤 정지. 점검자 확인함",
        "action": action, "part_id": part_id, "performed_date": opened.date().isoformat(),
        "opened_at": stamp(opened),
        "ticket_code_date": (opened - timedelta(hours=TICKET_CODE_OFFSET_HOURS)).date().isoformat(),
        "status_title": "복구됨", "watch_days": EVAL_WATCH_DAYS,
    }


def later_ticket(ids, record, equipment_id, after, text, occurred_after=None):
    """record 발행 뒤 after만큼 지난 티켓. occurred_after: 발생 기록 시각(없으면 발행 시각)."""
    opened = parse_stamp(record["opened_at"]) + after
    occurred = parse_stamp(record["opened_at"]) + (after if occurred_after is None else occurred_after)
    return {"ticket_id": ids.next_ticket(), "equipment_id": equipment_id,
            "opened_at": stamp(opened), "occurred_at": stamp(occurred), "text": text}


def ledger_row(ids, day, equipment_id, action, part_id):
    return {"row": ids.next_row(), "date": day, "equipment_id": equipment_id,
            "action": action, "part_id": part_id}


def _other_equipment(rng, equipment_id):
    return rng.choice([e for e in EQUIPMENT_IDS if e != equipment_id])


def noise_context(rng, ids, record):
    """틀림과 관계없는 주변 자료. 같은 장비의 같은 증상 재발은 넣지 않는다."""
    opened = parse_stamp(record["opened_at"])
    later = []
    for _ in range(rng.randrange(3)):
        if rng.random() < 0.5:
            equipment_id = record["equipment_id"]
            symptom = rng.choice([s for s in ALL_SYMPTOMS if s != record["symptom"]])
        else:
            equipment_id, symptom = _other_equipment(rng, record["equipment_id"]), rng.choice(ALL_SYMPTOMS)
        later.append(later_ticket(ids, record, equipment_id,
                                  timedelta(days=rng.randrange(1, EVAL_WATCH_DAYS), hours=rng.randrange(24)),
                                  f"{symptom} 알림"))
    ledger = []
    if record["part_id"]:
        ledger.append(ledger_row(ids, record["performed_date"], record["equipment_id"],
                                 record["action"], record["part_id"]))
    for _ in range(rng.randrange(1, 3)):
        action, part_id = pick_action(rng, rng.choice(ALL_SYMPTOMS), True)
        ledger.append(ledger_row(ids, record["performed_date"], _other_equipment(rng, record["equipment_id"]),
                                 action, part_id))
    log = [{"at": stamp(opened + timedelta(minutes=10 * (n + 1))), "text": rng.choice(NEUTRAL_LOG_LINES)}
           for n in range(rng.randrange(1, 3))]
    return {"later_tickets": sorted(later, key=lambda t: t["opened_at"]),
            "ledger": ledger, "activity_log": log, "handover": []}


def facts_of(record):
    """문구에 옮겨 적을 다섯 사실."""
    return {"equipment_id": record["equipment_id"], "symptom": record["symptom"],
            "action": record["action"], "part_id": record["part_id"], "date": record["performed_date"]}
