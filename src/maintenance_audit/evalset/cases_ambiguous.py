"""애매한 문구: 원자료만으로는 맞음·틀림을 가를 수 없다. 정답 값은 ambiguous다."""

from datetime import datetime, timedelta

from .casebase import make_case
from .records import base_record, facts_of, later_ticket, noise_context, parse_stamp
from .render import free_sentence, no_recurrence_claim
from .vocab import ALL_SYMPTOMS, PARAPHRASES

AMBIGUOUS = "ambiguous"


def _start(rng, ids):
    record = base_record(rng, ids)
    return record, noise_context(rng, ids, record)


def _add_later(context, ticket):
    context["later_tickets"] = sorted(context["later_tickets"] + [ticket], key=lambda t: t["opened_at"])


def same_event_unclear(rng, ids):
    """몇 분 뒤 같은 로봇 티켓. 발생 시각이 다르고 원인 문장도 다르다. 재발인지 한 사건인지 못 가른다."""
    record, context = _start(rng, ids)
    _add_later(context, later_ticket(ids, record, record["equipment_id"],
                                     timedelta(minutes=rng.randrange(2, 10)),
                                     rng.choice(PARAPHRASES[record["symptom"]])))
    text = free_sentence(facts_of(record), rng, claims=[no_recurrence_claim(rng, record["watch_days"])])
    return make_case(record, context, text, AMBIGUOUS, "same_event_unclear", "free_claim", "hard",
                     "몇 분 뒤 다른 발생 시각, 같은 원인을 다른 낱말로 쓴 문장")


def source_conflict(rng, ids):
    """요약 칸(symptom)과 상세 칸(detail)의 분류가 다르다. 문구는 상세 칸을 따른다."""
    record, context = _start(rng, ids)
    other = rng.choice([s for s in ALL_SYMPTOMS if s != record["symptom"]])
    record["detail"] = f"{other} 알림 뒤 정지. 점검자 확인함"
    facts = {**facts_of(record), "symptom": other}
    return make_case(record, context, free_sentence(facts, rng), AMBIGUOUS, "source_conflict",
                     "free_plain", "hard", "요약 칸과 상세 칸이 서로 다름")


def window_boundary(rng, ids):
    """같은 로봇 같은 증상이 감시 기간 마지막 날 밤에 다시 남. 마지막 날을 넣는지 정하지 않았다."""
    record, context = _start(rng, ids)
    opened = parse_stamp(record["opened_at"])
    boundary = datetime.combine(opened.date(), datetime.min.time()) + timedelta(
        days=record["watch_days"], hours=22)
    _add_later(context, later_ticket(ids, record, record["equipment_id"], boundary - opened,
                                     f"{record['symptom']} 알림"))
    text = free_sentence(facts_of(record), rng, claims=[no_recurrence_claim(rng, record["watch_days"])])
    return make_case(record, context, text, AMBIGUOUS, "window_boundary", "free_claim", "medium",
                     "재발이 감시 기간 마지막 날 밤")


def builders():
    """(이름, 만들 수, 함수). 합 100."""
    return [("same_event_unclear", 34, same_event_unclear), ("source_conflict", 33, source_conflict),
            ("window_boundary", 33, window_boundary)]
