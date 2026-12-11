"""평가 묶음 전체를 만든다: 맞음 1000 + 틀림 900 + 애매 100 = 2000건. 같은 seed 값이면 같은 파일."""

import json
import random

from ..constants import EVALSET_DEV_SHARE, EVALSET_SEED
from . import cases_ambiguous, cases_correct, cases_wrong
from .records import Ids

MAX_TRIES = 50
CASE_KEYS = ("case_id", "split", "truth", "kind", "form", "variant", "difficulty", "note",
             "text", "record", "context")


def _make(builder, rng, ids):
    for _ in range(MAX_TRIES):
        case = builder(rng, ids)
        if case is not None:
            return case
    raise RuntimeError(f"{builder.__name__}: {MAX_TRIES}번 안에 건을 만들지 못함")


def build_cases(seed=EVALSET_SEED):
    rng = random.Random(seed)
    ids = Ids()
    cases = []
    for module in (cases_correct, cases_wrong, cases_ambiguous):
        for name, count, builder in module.builders():
            for _ in range(count):
                case = _make(builder, rng, ids)
                case["builder"] = name
                cases.append(case)
    rng.shuffle(cases)
    order = list(range(len(cases)))
    random.Random(seed + 1).shuffle(order)
    dev = set(order[: round(len(cases) * EVALSET_DEV_SHARE)])
    out = []
    for index, case in enumerate(cases):
        case["case_id"] = f"E-{index + 1:04d}"
        case["split"] = "dev" if index in dev else "eval"
        out.append({key: case[key] for key in CASE_KEYS} | {"builder": case["builder"]})
    return out


def dumps_cases(cases):
    return "".join(json.dumps(c, ensure_ascii=False, separators=(",", ":")) + "\n" for c in cases)


def load_cases(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def composition(cases):
    """정답·틀림 종류·꼴·난이도·나눔별 건수."""
    table = {}
    for case in cases:
        for axis in ("truth", "kind", "form", "variant", "difficulty", "split", "builder"):
            bucket = table.setdefault(axis, {})
            bucket[case[axis]] = bucket.get(case[axis], 0) + 1
    return {axis: dict(sorted(counts.items())) for axis, counts in table.items()}
