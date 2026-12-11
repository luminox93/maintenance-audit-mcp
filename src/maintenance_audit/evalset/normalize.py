"""문구에서 다섯 사실을 뽑는다: 날짜 표기·띄어쓰기·칸 차례를 정규화하고 낱말 사전으로 찾는다.

사전은 표준 증상·조치 낱말과 흔한 철자 셋뿐이다. 말 바꿔 쓰기 사전은 일부러 두지 않는다
(평가 묶음 생성기의 말 바꿔 쓰기 목록을 그대로 넣으면 묶음에 맞춘 검사기가 된다).
"""

import re
from datetime import date

from .vocab import ALL_SYMPTOMS, FIELD_RECOVERY, SYMPTOM_ACTIONS, SYMPTOM_PARTS

SPELLING = {"바테리": "배터리", "센써": "센서", "모타": "모터"}
PART_NAMES = sorted({name for names in SYMPTOM_PARTS.values() for name in names})
ACTIONS = sorted({a for pair in SYMPTOM_ACTIONS.values() for a in pair}
                 | {f"{name} 교체" for name in PART_NAMES} | {FIELD_RECOVERY})

_EQUIPMENT_RES = (re.compile(r"R-?(\d{3})(?!\d)"), re.compile(r"(\d{1,3})번\s*로봇"),
                  re.compile(r"로봇\s*(\d{1,3})번"), re.compile(r"장비\s*(\d{3})(?!\d)"),
                  re.compile(r"(?:^|\s)(\d{3})(?=[\s:,)]|$)"))
_PART_RES = (re.compile(r"P-?(\d{3})(?!\d)"), re.compile(r"(\d{1,3})번\s*부품"))
_NO_PART_RE = re.compile(r"부품\s*없음|부품은\s*쓰지\s*않|^없음$")
_FULL_DATE_RES = (re.compile(r"(20\d\d)[-./](\d{1,2})[-./](\d{1,2})"),)
_SHORT_DATE_RES = (re.compile(r"(\d{1,2})월\s*(\d{1,2})일"),
                   re.compile(r"(?<![\d\-/.])(\d{1,2})[-/](\d{1,2})(?![\d\-/])"))
FIVE_SEPARATORS = (" | ", " / ")


def squash(text):
    """띄어쓰기를 없애고 사전 철자로 바꾼다."""
    out = re.sub(r"\s+", "", text or "")
    for wrong, right in SPELLING.items():
        out = out.replace(wrong, right)
    return out


def find_equipment(text):
    """처음 나온 장비 번호와, 문구에 나온 장비 번호 전체(차례대로)."""
    found = []
    for pattern in _EQUIPMENT_RES:
        for match in pattern.finditer(text):
            found.append((match.start(), f"R-{int(match.group(1)):03d}"))
    ordered = [eq for _, eq in sorted(found)]
    unique = list(dict.fromkeys(ordered))
    return (unique[0] if unique else None), unique


def find_part(text):
    """('none' 또는 부품 번호 또는 None(못 찾음))."""
    for pattern in _PART_RES:
        match = pattern.search(text)
        if match:
            return f"P-{int(match.group(1)):03d}"
    return "none" if _NO_PART_RE.search(text.strip()) else None


def find_date(text, year):
    """정비 날짜(ISO). 연도가 없으면 year를 쓴다. 못 찾으면 None."""
    for pattern in _FULL_DATE_RES:
        match = pattern.search(text)
        if match:
            return _iso(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    for pattern in _SHORT_DATE_RES:
        match = pattern.search(text)
        if match:
            return _iso(year, int(match.group(1)), int(match.group(2)))
    return None


def _iso(year, month, day):
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _found_words(text, words):
    squashed = squash(text)
    hits = {w for w in words if squash(w) in squashed}
    return {w for w in hits if not any(w != o and squash(w) in squash(o) for o in hits)}


def find_symptoms(text):
    return _found_words(text, ALL_SYMPTOMS)


def find_actions(text):
    return _found_words(text, ACTIONS)


def split_five(text):
    """다섯 칸 꼴이면 칸 목록, 아니면 None. 앞뒤 공백·줄바꿈은 벗긴다."""
    for separator in FIVE_SEPARATORS:
        fields = [f.strip() for f in text.strip().split(separator)]
        if len(fields) == 5:
            return fields
    return None


def extract(text, year):
    """문구에서 뽑은 값. 칸 차례가 바뀌어도 값의 꼴로 가린다."""
    body = text.strip()
    eq, all_eq = find_equipment(body)
    return {"equipment_id": eq, "equipment_all": all_eq, "part": find_part_any(body),
            "date": find_date(body, year), "symptoms": find_symptoms(body),
            "actions": find_actions(body), "five_field": split_five(body) is not None}


def find_part_any(body):
    fields = split_five(body)
    if fields:
        for field in fields:
            if _NO_PART_RE.search(field) or any(p.fullmatch(field) for p in _PART_RES):
                return find_part(field)
        return None
    return find_part(body)
