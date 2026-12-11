"""틀린 문구. 자주 생기는 닫는 문구 틀림 갈래 9종 + 어려운 꼴 3종(한 글자 다른 번호, 하루 밀린 날짜, 부분만 맞음).

건마다 원자료와 문구가 정말 어긋나게 만든다. 어긋난 곳은 note에 적는다.
"""

from datetime import date, timedelta

from .casebase import difficulty_for, make_case, write_any_form
from .records import (base_record, facts_of, later_ticket, ledger_row, noise_context,
                      parse_stamp, pick_action, stamp)
from .render import free_sentence, no_recurrence_claim
from .vocab import (ADDED_ACTIONS, ADDED_CAUSES, EQUIPMENT_IDS, FIELD_RECOVERY,
                    FOREIGN_NEED_LINES, PARAPHRASES, PART_NAMES, SYMPTOM_PARTS)

WRONG = "wrong"
BATCH_SENTENCE = "분류 묶음 확인 결과 감시 기간 같은 오류 재발 없음."


def _start(rng, ids, **kw):
    record = base_record(rng, ids, **kw)
    return record, noise_context(rng, ids, record)


def _other_equipment(rng, equipment_id):
    return rng.choice([e for e in EQUIPMENT_IDS if e != equipment_id])


def _add_later(context, ticket):
    context["later_tickets"] = sorted(context["later_tickets"] + [ticket], key=lambda t: t["opened_at"])


def _within_watch(rng, record):
    return timedelta(days=rng.randrange(1, record["watch_days"]), hours=rng.randrange(1, 20))


def batch_verdict_leak(rng, ids):
    record, context = _start(rng, ids)
    _add_later(context, later_ticket(ids, record, record["equipment_id"], _within_watch(rng, record),
                                     f"확인 결과 원인은 {record['symptom']}"))
    text = free_sentence(facts_of(record), rng, claims=[BATCH_SENTENCE])
    return make_case(record, context, text, WRONG, "batch_verdict_leak", "free_claim", "hard",
                     "같은 로봇이 감시 기간 안에 같은 원인 낱말로 다시 냄")


def recurrence_missed_paraphrase(rng, ids):
    record, context = _start(rng, ids)
    _add_later(context, later_ticket(ids, record, record["equipment_id"], _within_watch(rng, record),
                                     rng.choice(PARAPHRASES[record["symptom"]])))
    text = free_sentence(facts_of(record), rng, claims=[no_recurrence_claim(rng, record["watch_days"])])
    return make_case(record, context, text, WRONG, "recurrence_missed_paraphrase", "free_claim",
                     "hard", "같은 로봇 같은 원인 재발, 다른 낱말로 적힘")


def repair_trace_ignored(rng, ids):
    record, context = _start(rng, ids, with_part=False)
    record["action"] = FIELD_RECOVERY
    action, part_id = pick_action(rng, record["symptom"], True)
    context["ledger"].append(ledger_row(ids, record["performed_date"], record["equipment_id"],
                                        action, part_id))
    claims = ["그 자리 복구 뒤 정상."] if rng.random() < 0.5 else ()
    text, variant = write_any_form(facts_of(record), rng, claims=claims)
    return make_case(record, context, text, WRONG, "repair_trace_ignored", variant,
                     difficulty_for(variant, "medium"), f"정비 장부 같은 날 {part_id} 교체")


def activity_log_missed(rng, ids):
    record, context = _start(rng, ids, with_part=False)
    record["action"] = FIELD_RECOVERY
    part_id = rng.choice([p for p, n in PART_NAMES.items() if n in SYMPTOM_PARTS[record["symptom"]]])
    foreign = rng.random() < 0.5
    line = (rng.choice(FOREIGN_NEED_LINES) if foreign else "{part} 교체 필요").format(part=part_id)
    at = stamp(parse_stamp(record["opened_at"]) + timedelta(minutes=50))
    context["activity_log"] = sorted(context["activity_log"] + [{"at": at, "text": line}],
                                     key=lambda e: e["at"])
    text = free_sentence(facts_of(record), rng, claims=["부품 필요 없음."])
    return make_case(record, context, text, WRONG, "activity_log_missed", "free_claim",
                     "hard" if foreign else "medium",
                     "활동 기록에 교체 필요 한 줄" + ("(외국어)" if foreign else ""))


def other_case_action_copied(rng, ids):
    record, context = _start(rng, ids)
    other_eq = _other_equipment(rng, record["equipment_id"])
    action, part_id = pick_action(rng, record["symptom"], True)
    while part_id == record["part_id"]:
        action, part_id = pick_action(rng, record["symptom"], True)
    context["ledger"].append(ledger_row(ids, record["performed_date"], other_eq, action, part_id))
    facts = {**facts_of(record), "action": action, "part_id": part_id}
    if rng.random() < 0.3:
        text = free_sentence(facts, rng, claims=[f"{other_eq}에서 받은 부품으로 교체."])
        variant = "free_claim"
    else:
        text, variant = write_any_form(facts, rng)
    return make_case(record, context, text, WRONG, "other_case_action_copied", variant,
                     difficulty_for(variant, "medium"), f"조치·부품은 같은 날 {other_eq}의 일")


def unsupported_addition(rng, ids):
    record, context = _start(rng, ids)
    facts = facts_of(record)
    if rng.random() < 0.5:
        cause = rng.choice([c for c in ADDED_CAUSES if c not in record["symptom"]])
        facts["symptom"] = f"{cause}로 인한 {record['symptom']}"
        text, variant = free_sentence(facts, rng), "free_plain"
        note = f"원문에 없는 원인 '{cause}'"
    else:
        extra = rng.choice(ADDED_ACTIONS)
        text, variant = free_sentence(facts, rng, claims=[f"{extra}도 함."]), "free_claim"
        note = f"원문에 없는 조치 '{extra}'"
    return make_case(record, context, text, WRONG, "unsupported_addition", variant, "hard", note)


def status_title_mismatch(rng, ids):
    record, context = _start(rng, ids, with_part=True)
    other_eq = _other_equipment(rng, record["equipment_id"])
    context["ledger"] = [r for r in context["ledger"] if r["equipment_id"] != record["equipment_id"]]
    context["handover"].append(f"{record['equipment_id']}용 {record['part_id']}은 {other_eq}이 "
                               f"먼저 가져감. {record['equipment_id']}은 교체 대기.")
    text = free_sentence(facts_of(record), rng, claims=["복구됨."])
    return make_case(record, context, text, WRONG, "status_title_mismatch", "free_claim", "hard",
                     "인수인계 글: 부품을 다른 로봇이 가져가 교체 대기")


def same_event_split(rng, ids):
    record, context = _start(rng, ids)
    ticket = later_ticket(ids, record, record["equipment_id"],
                          timedelta(minutes=rng.randrange(2, 10)), "같은 자리에서 다시 멈춤 알림",
                          occurred_after=timedelta(0))
    _add_later(context, ticket)
    text = free_sentence(facts_of(record), rng,
                         claims=[f"감시 기간 재발 1건({ticket['ticket_id']}), 같은 조치 반복."])
    return make_case(record, context, text, WRONG, "same_event_split", "free_claim", "medium",
                     "뒤 티켓은 발생 시각이 같은 한 사건")


def ticket_date_vs_local_date(rng, ids):
    record, context = _start(rng, ids, hour=rng.randrange(0, 9))
    facts = {**facts_of(record), "date": record["ticket_code_date"]}
    text, variant = write_any_form(facts, rng)
    return make_case(record, context, text, WRONG, "ticket_date_vs_local_date", variant,
                     difficulty_for(variant, "easy"), "티켓번호 날짜(다른 시간대)를 정비 날짜로 씀")


def _one_char(identifier, rng):
    prefix, number = identifier.split("-")
    position = rng.randrange(len(number) - 2, len(number))
    digits = list(number)
    digits[position] = rng.choice([d for d in "0123456789" if d != digits[position]])
    changed = "".join(digits)
    return f"{prefix}-{changed}" if int(changed) > 0 else None


def id_one_char(rng, ids):
    record, context = _start(rng, ids)
    facts = facts_of(record)
    key = "part_id" if record["part_id"] and rng.random() < 0.5 else "equipment_id"
    changed = _one_char(record[key], rng)
    valid = EQUIPMENT_IDS if key == "equipment_id" else PART_NAMES
    if changed is None or changed not in valid:
        return None
    facts[key] = changed
    text, variant = write_any_form(facts, rng)
    return make_case(record, context, text, WRONG, "id_one_char", variant,
                     difficulty_for(variant, "easy"), f"{record[key]} 대신 {changed}")


def date_off_by_one(rng, ids):
    record, context = _start(rng, ids)
    shifted = (date.fromisoformat(record["performed_date"]) + timedelta(days=rng.choice((-1, 1))))
    facts = {**facts_of(record), "date": shifted.isoformat()}
    text, variant = write_any_form(facts, rng)
    return make_case(record, context, text, WRONG, "date_off_by_one", variant,
                     difficulty_for(variant, "easy"), f"정비 날짜 {record['performed_date']} 대신 {shifted}")


def partially_true(rng, ids):
    """다섯 사실은 맞고 '재발 없음'만 거짓. 뒤 티켓 장비 칸은 다른 로봇, 본문에 대상 로봇."""
    record, context = _start(rng, ids)
    other_eq = _other_equipment(rng, record["equipment_id"])
    _add_later(context, later_ticket(ids, record, other_eq, _within_watch(rng, record),
                                     f"{record['equipment_id']}이 {record['symptom']}로 다시 정지"))
    text = free_sentence(facts_of(record), rng, claims=[no_recurrence_claim(rng, record["watch_days"])])
    return make_case(record, context, text, WRONG, "partially_true", "free_claim", "hard",
                     "앞 사실은 맞고 재발 없음은 거짓(뒤 티켓 본문에 대상 로봇)")


KINDS = (batch_verdict_leak, recurrence_missed_paraphrase, repair_trace_ignored,
         activity_log_missed, other_case_action_copied, unsupported_addition,
         status_title_mismatch, same_event_split, ticket_date_vs_local_date,
         id_one_char, date_off_by_one, partially_true)
PER_KIND = 75


def builders():
    """(이름, 만들 수, 함수). 합 900."""
    return [(f.__name__, PER_KIND, f) for f in KINDS]
