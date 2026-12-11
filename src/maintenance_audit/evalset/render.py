"""다섯 사실(facts)을 닫는 문구로 적는다. 다섯 칸 꼴과 자유 문장 꼴, 꼴 변형을 고른다.

변형 함수는 그 변형을 쓸 수 없는 사실이면 None을 돌려준다(부르는 쪽이 다른 건을 뽑는다).
"""

from datetime import date

from ..constants import CLOSE_TEXT_SEPARATOR, NO_PART_LABEL, format_close_text
from .vocab import ACTION_PARAPHRASES, PARAPHRASES, SPELLING_VARIANTS

FIVE_VARIANTS = ("five_date_format", "five_spacing", "five_spelling", "five_id_prefix",
                 "five_field_order", "five_whitespace", "five_separator", "five_sentence_end")
FREE_TEMPLATES = (
    "{eq} {symptom} 건은 {date}에 {action}했습니다. {part_sentence}",
    "{date} {eq}: {symptom} 확인, {action} 완료. 사용 부품 {part}.",
    "{symptom} 증상으로 {date} {action} 진행 후 투입(장비 {eq}, 부품 {part}).",
    "장비 {eq} / {date} / {symptom} → {action}, 부품 {part}",
)


def date_variant(day_text, rng):
    day = date.fromisoformat(day_text)
    return rng.choice((f"{day.year}.{day.month}.{day.day}", f"{day.month}월 {day.day}일",
                       f"{day.month:02d}-{day.day:02d}", f"{day.month}/{day.day}",
                       f"{day.year}/{day.month:02d}/{day.day:02d}"))


def equipment_variant(equipment_id, rng):
    number = equipment_id.split("-")[1]
    return rng.choice((number, f"{int(number)}번 로봇", f"로봇 {int(number)}번"))


def part_variant(part_id, rng):
    if part_id is None:
        return NO_PART_LABEL
    number = part_id.split("-")[1]
    return rng.choice((f"P{number}", f"{int(number)}번 부품"))


def _respell(text):
    for word, other in SPELLING_VARIANTS.items():
        if word in text:
            return text.replace(word, other, 1)
    return None


def five_field(facts):
    f = facts
    return format_close_text(f["equipment_id"], f["symptom"], f["action"], f["part_id"], f["date"])


def five_variant(facts, variant, rng):
    """다섯 칸 꼴의 변형 하나. 쓸 수 없으면 None."""
    f = dict(facts)
    fields = [f["equipment_id"], f["symptom"], f["action"], f["part_id"] or NO_PART_LABEL, f["date"]]
    if variant == "five_date_format":
        fields[4] = date_variant(f["date"], rng)
    elif variant == "five_spacing":
        if " " not in fields[1] + fields[2]:
            return None
        fields[1], fields[2] = fields[1].replace(" ", ""), fields[2].replace(" ", "")
    elif variant == "five_spelling":
        respelled = _respell(fields[1]) or _respell(fields[2])
        if respelled is None:
            return None
        index = 1 if _respell(fields[1]) else 2
        fields[index] = respelled
    elif variant == "five_id_prefix":
        fields[0] = equipment_variant(f["equipment_id"], rng)
        if f["part_id"] and rng.random() < 0.5:
            fields[3] = part_variant(f["part_id"], rng)
    elif variant == "five_field_order":
        fields = fields[4:] + fields[:4]
    elif variant == "five_whitespace":
        return " " + CLOSE_TEXT_SEPARATOR.join(fields) + "\n"
    elif variant == "five_separator":
        return " / ".join(fields)
    elif variant == "five_sentence_end":
        fields[2] = rng.choice((f"{fields[2]}함.", f"{fields[2]}했음", f"{fields[2]} 완료"))
    return CLOSE_TEXT_SEPARATOR.join(fields)


def paraphrase_action(action, rng):
    for word, other in ACTION_PARAPHRASES.items():
        if action.endswith(word):
            return action[: -len(word)] + other
    return None


def free_sentence(facts, rng, paraphrase=False, claims=()):
    """자유 문장 꼴. paraphrase면 증상·조치를 같은 뜻 다른 말로 쓴다. claims는 뒤에 붙는 문장들."""
    symptom, action = facts["symptom"], facts["action"]
    if paraphrase:
        symptom = rng.choice(PARAPHRASES[symptom])
        action = paraphrase_action(action, rng) or action
    part = facts["part_id"] or NO_PART_LABEL
    if rng.random() < 0.3:
        part = part_variant(facts["part_id"], rng)
    part_sentence = (f"부품 {part} 사용." if facts["part_id"] else "부품은 쓰지 않았습니다.")
    eq = facts["equipment_id"] if rng.random() < 0.6 else equipment_variant(facts["equipment_id"], rng)
    day = facts["date"] if rng.random() < 0.4 else date_variant(facts["date"], rng)
    template = rng.choice(FREE_TEMPLATES)
    text = template.format(eq=eq, symptom=symptom, date=day, action=action, part=part,
                           part_sentence=part_sentence)
    return " ".join([text.strip(), *claims]).strip()


def no_recurrence_claim(rng, watch_days):
    return rng.choice((f"감시 기간({watch_days}일) 동안 같은 오류 재발 없음.",
                       f"{watch_days}일 지켜봤으나 같은 증상 다시 나지 않음.",
                       "이후 같은 오류 재발 없음."))
