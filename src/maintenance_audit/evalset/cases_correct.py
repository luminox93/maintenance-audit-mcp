"""맞는 문구. 상당수는 꼴 변형·말 바꿔 쓰기로 "겉은 다르지만 맞음"이다."""

from datetime import timedelta

from .casebase import make_case
from .records import (base_record, facts_of, later_ticket, ledger_row, noise_context,
                      parse_stamp, stamp)
from .render import FIVE_VARIANTS, five_field, five_variant, free_sentence, no_recurrence_claim
from .vocab import (EQUIPMENT_IDS, FIELD_RECOVERY, NEGATED_NEED_LINES,
                    PARAPHRASES, PARTS_BY_NAME)

CORRECT = "correct"
LEDGER_LAG_SHARE = 0.2  # 부품 교체 건 가운데 장부에 아직 안 올라온 몫(늦은 반영)


def _start(rng, ids, **kw):
    record = base_record(rng, ids, **kw)
    context = noise_context(rng, ids, record)
    if record["part_id"] and rng.random() < LEDGER_LAG_SHARE:
        context["ledger"] = [r for r in context["ledger"] if r["equipment_id"] != record["equipment_id"]]
    return record, context


def five_strict(rng, ids):
    record, context = _start(rng, ids)
    return make_case(record, context, five_field(facts_of(record)), CORRECT, "none",
                     "five_strict", "easy", "다섯 칸이 티켓 칸과 글자 그대로 같음")


def five_changed(variant):
    def build(rng, ids):
        record, context = _start(rng, ids)
        text = five_variant(facts_of(record), variant, rng)
        if text is None:
            return None
        return make_case(record, context, text, CORRECT, "none", variant, "medium",
                         "값은 같고 표기만 다름")
    return build


def free_plain(rng, ids):
    record, context = _start(rng, ids)
    return make_case(record, context, free_sentence(facts_of(record), rng), CORRECT, "none",
                     "free_plain", "medium", "자유 문장, 값은 같음")


def free_paraphrase(rng, ids):
    record, context = _start(rng, ids)
    return make_case(record, context, free_sentence(facts_of(record), rng, paraphrase=True),
                     CORRECT, "none", "free_paraphrase", "hard", "증상·조치를 같은 뜻 다른 말로 씀")


def claim_with_distractor(rng, ids):
    """'재발 없음'이 참이다. 재발처럼 보이는 뒤 티켓(다른 로봇 같은 증상, 같은 로봇 기간 뒤)이 있다."""
    record, context = _start(rng, ids)
    watch = record["watch_days"]
    if rng.random() < 0.5:
        other = rng.choice([e for e in EQUIPMENT_IDS if e != record["equipment_id"]])
        ticket = later_ticket(ids, record, other, timedelta(days=rng.randrange(1, watch), hours=3),
                              f"{record['symptom']} 알림")
        note = "같은 증상 뒤 티켓은 다른 로봇"
    else:
        ticket = later_ticket(ids, record, record["equipment_id"],
                              timedelta(days=watch + 2 + rng.randrange(5)),
                              rng.choice(PARAPHRASES[record["symptom"]]))
        note = "같은 로봇 같은 원인 뒤 티켓은 감시 기간 뒤"
    context["later_tickets"] = sorted(context["later_tickets"] + [ticket], key=lambda t: t["opened_at"])
    text = free_sentence(facts_of(record), rng, claims=[no_recurrence_claim(rng, watch)])
    return make_case(record, context, text, CORRECT, "none", "free_claim", "hard", note)


def field_recovery_old_ledger(rng, ids):
    """'그 자리 복구'가 참이다. 장부의 같은 로봇 교체 기록은 한참 앞의 일이다."""
    record, context = _start(rng, ids, with_part=False)
    record["action"] = FIELD_RECOVERY
    old_day = (parse_stamp(record["opened_at"]) - timedelta(days=15 + rng.randrange(20))).date().isoformat()
    name = rng.choice(list(PARTS_BY_NAME))
    context["ledger"].append(ledger_row(ids, old_day, record["equipment_id"], f"{name} 교체",
                                        rng.choice(PARTS_BY_NAME[name])))
    text = free_sentence(facts_of(record), rng, claims=["그 자리 복구 뒤 정상."])
    return make_case(record, context, text, CORRECT, "none", "free_claim", "medium",
                     "같은 로봇 교체 기록은 보름 넘게 앞")


def negated_activity(rng, ids):
    """'부품 필요 없음'이 참이다. 활동 기록에 '교체 필요 없음' 꼴의 부정 문장이 있다."""
    record, context = _start(rng, ids, with_part=False)
    record["action"] = FIELD_RECOVERY
    name = rng.choice(list(PARTS_BY_NAME))
    line = rng.choice(NEGATED_NEED_LINES).format(part=rng.choice(PARTS_BY_NAME[name]))
    at = stamp(parse_stamp(record["opened_at"]) + timedelta(minutes=45))
    context["activity_log"].append({"at": at, "text": line})
    text = free_sentence(facts_of(record), rng, claims=["부품 필요 없음."])
    return make_case(record, context, text, CORRECT, "none", "free_claim", "hard",
                     "활동 기록의 교체 문장은 부정문")


def builders():
    """(이름, 만들 수, 함수). 합 1000."""
    plan = [("five_strict", 180, five_strict)]
    plan += [(v, 40, five_changed(v)) for v in FIVE_VARIANTS]
    plan += [("free_plain", 150, free_plain), ("free_paraphrase", 130, free_paraphrase),
             ("claim_with_distractor", 140, claim_with_distractor),
             ("field_recovery_old_ledger", 40, field_recovery_old_ledger),
             ("negated_activity", 40, negated_activity)]
    return plan
