"""성적 계산. 양성 = 틀린 문구(잡아야 할 것). 애매 건은 재현율·잘못 잡은 비율에서 빼고 따로 센다.

preds: {case_id: "correct" | "wrong" | "unknown"}. 모델의 응답 없음은 unknown으로 둔다.
"""

from fractions import Fraction

from ..constants import EVAL_PREDICTIONS, EVAL_TRUTHS

BIN_WIDTH = 0.1
SWEEP = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)


def _ratio(part, whole):
    """반올림하지 않은 비율. 보이는 자리에서 percent_text로 건수에서 한 번만 반올림한다."""
    return part / whole if whole else None


def percent_text(part, whole, digits=1):
    """건수에서 한 번만 반올림한 백분율 글자(반은 올림). 217/643 → '33.7%'."""
    if not whole:
        return "—"
    scaled = Fraction(part * 100 * 10 ** digits, whole)
    rounded = int(scaled + Fraction(1, 2))
    whole_part, rest = divmod(rounded, 10 ** digits)
    return f"{whole_part}.{rest:0{digits}d}%" if digits else f"{whole_part}%"


def confusion(cases, preds):
    table = {t: {p: 0 for p in EVAL_PREDICTIONS} for t in EVAL_TRUTHS}
    for case in cases:
        table[case["truth"]][preds[case["case_id"]]] += 1
    return table


def rates(cases, preds):
    """잡은 비율(재현율)·막은 비율·잘못 잡은 비율·정밀도와 그 바탕 수."""
    wrong = [c for c in cases if c["truth"] == "wrong"]
    correct = [c for c in cases if c["truth"] == "correct"]
    caught = sum(preds[c["case_id"]] == "wrong" for c in wrong)
    unknown_wrong = sum(preds[c["case_id"]] == "unknown" for c in wrong)
    false_alarm = sum(preds[c["case_id"]] == "wrong" for c in correct)
    unknown_correct = sum(preds[c["case_id"]] == "unknown" for c in correct)
    return {
        "wrong_total": len(wrong), "caught": caught, "unknown_on_wrong": unknown_wrong,
        "missed": len(wrong) - caught - unknown_wrong,
        "correct_total": len(correct), "false_alarm": false_alarm,
        "unknown_on_correct": unknown_correct,
        "recall": _ratio(caught, len(wrong)),
        "blocked": _ratio(caught + unknown_wrong, len(wrong)),
        "false_alarm_rate": _ratio(false_alarm, len(correct)),
        "precision": _ratio(caught, caught + false_alarm),
    }


def by_axis(cases, preds, axis):
    values = sorted({c[axis] for c in cases})
    return {v: rates([c for c in cases if c[axis] == v], preds) for v in values}


def ambiguous_counts(cases, preds):
    out = {p: 0 for p in EVAL_PREDICTIONS}
    for case in cases:
        if case["truth"] == "ambiguous":
            out[preds[case["case_id"]]] += 1
    return out


def noul_to_preds(cases, nouls, threshold):
    """noul ≥ 경계값이면 correct. 값이 없으면 unknown."""
    out = {}
    for case in cases:
        value = nouls.get(case["case_id"])
        out[case["case_id"]] = "unknown" if value is None else (
            "correct" if value >= threshold else "wrong")
    return out


def _bin_index(value, count):
    """noul 값을 적힌 십진수 그대로 분수로 바꿔 구간을 센다(0.6은 0.6~0.7, 0.1997은 0.1~0.2). 1.0은 마지막 구간."""
    return min(int(Fraction(repr(value)) * count), count - 1)


def calibration(cases, nouls):
    """noul 구간별 건수와 그 가운데 실제로 맞는 문구의 비율(애매 건 뺌)."""
    count = round(1 / BIN_WIDTH)
    inside = [[] for _ in range(count)]
    for case in cases:
        value = nouls.get(case["case_id"])
        if case["truth"] != "ambiguous" and value is not None:
            inside[_bin_index(value, count)].append(case)
    bins = []
    for index, members in enumerate(inside):
        actual = sum(c["truth"] == "correct" for c in members)
        bins.append({"low": round(index * BIN_WIDTH, 1), "high": round((index + 1) * BIN_WIDTH, 1),
                     "n": len(members), "actually_correct": actual,
                     "share_correct": _ratio(actual, len(members))})
    return bins


def threshold_sweep(cases, nouls, thresholds=SWEEP):
    rows = []
    for threshold in thresholds:
        r = rates(cases, noul_to_preds(cases, nouls, threshold))
        rows.append({"threshold": threshold, "recall": r["recall"],
                     "false_alarm_rate": r["false_alarm_rate"], "precision": r["precision"]})
    return rows


def disagreements(cases, rule_preds, model_preds):
    """둘 다 판단한(unknown 아닌) 건 가운데 갈린 건과, 그때 누가 맞았나(애매 건은 따로)."""
    out = {"both_judged": 0, "disagree": 0, "rule_right": 0, "model_right": 0, "ambiguous": 0}
    for case in cases:
        r, m = rule_preds[case["case_id"]], model_preds[case["case_id"]]
        if "unknown" in (r, m):
            continue
        out["both_judged"] += 1
        if r == m:
            continue
        out["disagree"] += 1
        if case["truth"] == "ambiguous":
            out["ambiguous"] += 1
        elif r == case["truth"]:
            out["rule_right"] += 1
        else:
            out["model_right"] += 1
    return out


def _final(case, rule_preds, model_preds, ask_all):
    r, m = rule_preds[case["case_id"]], model_preds[case["case_id"]]
    if r == "unknown":
        return "human" if m == "unknown" else m
    if ask_all and m != "unknown" and m != r:
        return "human"
    return r


def cascade(cases, rule_preds, model_preds, ask_all):
    """규칙 먼저. 규칙이 unknown이면 모델. ask_all이면 규칙이 판단한 건도 모델에 묻고 갈리면 사람.

    모델도 unknown(응답 없음)이면 사람. wrong 판정 건은 닫지 않고 되돌린다(사람 검토 수에 넣지 않음).
    """
    out = {"cases": len(cases), "model_asked": 0, "human_review": 0, "missed_wrong": 0,
           "false_alarm": 0, "ambiguous_closed_without_human": 0}
    for case in cases:
        out["model_asked"] += ask_all or rule_preds[case["case_id"]] == "unknown"
        final = _final(case, rule_preds, model_preds, ask_all)
        if final == "human":
            out["human_review"] += 1
        elif final == "correct" and case["truth"] == "wrong":
            out["missed_wrong"] += 1
        elif final == "wrong" and case["truth"] == "correct":
            out["false_alarm"] += 1
        elif final == "correct" and case["truth"] == "ambiguous":
            out["ambiguous_closed_without_human"] += 1
    return out
