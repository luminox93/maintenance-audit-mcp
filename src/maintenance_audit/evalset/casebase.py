"""건 하나의 꼴과, 사실을 정한 꼴로 적는 공통 함수."""

from .render import FIVE_VARIANTS, five_field, five_variant, free_sentence

FORM_FIVE = "five_field"
FORM_FREE = "free_sentence"


def make_case(record, context, text, truth, kind, variant, difficulty, note=""):
    """note: 정답의 근거를 사람이 읽을 한 줄(판정기에 넘기지 않는다)."""
    form = FORM_FIVE if variant.startswith("five_") else FORM_FREE
    return {"record": record, "context": context, "text": text, "truth": truth, "kind": kind,
            "form": form, "variant": variant, "difficulty": difficulty, "note": note}


def write_any_form(facts, rng, claims=(), five_share=0.6):
    """다섯 칸(엄격·변형) 또는 자유 문장으로 적는다. (문구, 변형 이름). claims가 있으면 자유 문장만."""
    roll = rng.random()
    if not claims and roll < five_share / 2:
        return five_field(facts), "five_strict"
    if not claims and roll < five_share:
        variant = rng.choice(FIVE_VARIANTS)
        text = five_variant(facts, variant, rng)
        if text is not None:
            return text, variant
    return free_sentence(facts, rng, claims=claims), "free_plain" if not claims else "free_claim"


def difficulty_for(variant, base):
    """엄격한 다섯 칸이면 base, 변형·자유 문장이면 한 단계 위(최대 hard)."""
    if variant == "five_strict":
        return base
    return {"easy": "medium", "medium": "medium", "hard": "hard"}[base]
