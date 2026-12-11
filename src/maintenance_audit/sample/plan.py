"""정비 요청 40건의 역할·장비·증상·일시를 정한다.

역할이 심을 것(재발, 대기 부품, 틀린 닫는 문구 등)을 정한다.
재발 쌍 말고는 (장비, 증상) 짝이 겹치지 않게 해서 뜻하지 않은 재발이 생기지 않게 한다.
"""

from ..constants import SYMPTOMS, WRONG_CLOSE_TEXT_KINDS
from .catalog import EQUIPMENT_IDS, at, part_symptom

RECEIVED_PARTS = ("P-001", "P-003", "P-004", "P-005", "P-006", "P-007", "P-008", "P-013")
WAITING_PARTS = {"P-009": "requested", "P-010": "shipped", "P-011": "shipped"}
DRAFT_WAITING_PART = ("P-002", "requested")
CORRECTED_PART = ("P-015", "P-012")  # 처음 적은 부품 → 정정한 부품
DIRECT_MOUNT_PART = "P-014"  # 신청 없이 보관함에서 꺼내 단 부품

# 재발 쌍: (이름, 앞 요청 열린 날, 앞 요청 마지막 정비 날, 다음 요청 열린 날)
# pair1은 정비 일시를 늦게 정정해야만 10일 안에 든다(처음 적은 날은 열린 날).
RECURRENCE_PAIRS = (
    ("pair1", 10, 19, 24),
    ("pair2", 30, 31, 37),
    ("pair3", 45, 46, 49),
    ("pair4", 68, 69, 73),
)
NEAR_MISS_PAIR = ("near", 5, 6, 26)  # 같은 장비·증상이지만 10일 밖


def _spec(role, status, open_day, **extra):
    return {"role": role, "status": status, "open_day": open_day, **extra}


def _role_specs(rng):
    specs = []
    for name, first_open, first_perf, next_open in RECURRENCE_PAIRS + (NEAR_MISS_PAIR,):
        specs.append(_spec(f"{name}_first", "closed", first_open, pair=name, perf_day=first_perf))
        is_draft = name == "pair4"
        role = "hold_recurrence" if is_draft else f"{name}_next"
        specs.append(_spec(role, "open" if is_draft else "closed", next_open, pair=name,
                           draft=is_draft))
    specs[0]["typo_performed_day"] = RECURRENCE_PAIRS[0][1]
    for part_id in RECEIVED_PARTS:
        day = rng.randint(0, 70)
        specs.append(_spec("received_part", "closed", day, part=part_id, perf_day=day + 1))
    specs.append(_spec("direct_mount", "closed", rng.randint(0, 75), part=DIRECT_MOUNT_PART))
    specs.append(_spec("action_corrected", "closed", rng.randint(0, 75)))
    specs += [_spec("filler_closed", "closed", rng.randint(0, 75)) for _ in range(5)]
    open_day = lambda: rng.randint(62, 84)  # noqa: E731
    specs += [_spec(kind, "open", open_day(), draft=True) for kind in WRONG_CLOSE_TEXT_KINDS]
    specs.append(_spec("hold_waiting_part", "open", open_day(), draft=True,
                       waiting=DRAFT_WAITING_PART))
    original, corrected = CORRECTED_PART
    specs.append(_spec("correction_dependent", "open", open_day(), draft=True,
                       part=corrected, original_part=original))
    specs += [_spec("draft_ok", "open", open_day(), draft=True) for _ in range(4)]
    for part_id, status in WAITING_PARTS.items():
        specs.append(_spec("waiting_part", "open", open_day(), waiting=(part_id, status)))
    specs.append(_spec("open_plain", "open", open_day()))
    return specs


def _forced_symptom(spec):
    if "waiting" in spec:
        return part_symptom(spec["waiting"][0])
    if "part" in spec:
        return part_symptom(spec["part"])
    return None


def _assign_equipment_symptom(specs, rng):
    used = set()
    pair_combo = {}
    for spec in specs:
        if "pair" in spec and spec["pair"] in pair_combo:
            spec["equipment_id"], spec["symptom"] = pair_combo[spec["pair"]]
            continue
        symptom = _forced_symptom(spec)
        free = [(e, s) for e in EQUIPMENT_IDS for s in SYMPTOMS
                if (e, s) not in used and (symptom is None or s == symptom)]
        combo = rng.choice(free)
        used.add(combo)
        spec["equipment_id"], spec["symptom"] = combo
        if "pair" in spec:
            pair_combo[spec["pair"]] = combo


def _assign_times(specs, rng):
    for spec in specs:
        opened = at(spec["open_day"], rng.randint(8, 11), rng.randint(0, 59))
        perf_day = spec.get("perf_day", spec["open_day"] + rng.randint(0, 1))
        spec["opened"] = opened
        spec["performed"] = at(perf_day, rng.randint(13, 16), rng.randint(0, 59))


def plan_requests(rng):
    """역할을 정하고 열린 일시 차례로 T-0001부터 번호를 붙인다."""
    specs = _role_specs(rng)
    _assign_equipment_symptom(specs, rng)
    _assign_times(specs, rng)
    specs.sort(key=lambda spec: spec["opened"])
    for number, spec in enumerate(specs, start=1):
        spec["request_id"] = f"T-{number:04d}"
    return specs
