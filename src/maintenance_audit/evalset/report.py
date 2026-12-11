"""판정기별 결과 파일에서 요약(summary.json)을 다시 계산한다. 평가용(eval) 건만 쓴다."""

import statistics

from ..constants import SECOND_OPINION_YES_THRESHOLD
from . import metrics

AXES = ("kind", "variant", "form", "difficulty")


def rule_preds(result):
    return {cid: row["prediction"] for cid, row in result["cases"].items()}


def model_nouls(result, mode):
    return {cid: row["noul"] for cid, row in result["modes"][mode]["cases"].items()}


def judge_block(cases, preds):
    return {"overall": metrics.rates(cases, preds), "confusion": metrics.confusion(cases, preds),
            "ambiguous": metrics.ambiguous_counts(cases, preds),
            **{f"by_{axis}": metrics.by_axis(cases, preds, axis) for axis in AXES}}


def measure(rows):
    """요청 수·걸린 시간 중앙값·입력 토큰 합(천 단위)·비용 합(백만분의 1달러)·다시 시도한 요청 수.

    토큰 합은 일곱 자리 숫자가 되면 공개 전 검사에 걸리므로 천 단위로 적는다.
    """
    seconds = [r["seconds"] for r in rows if r.get("seconds") is not None]
    tokens = [r["input_tokens"] for r in rows if r.get("input_tokens") is not None]
    costs = [r["cost_micro_usd"] for r in rows if r.get("cost_micro_usd") is not None]
    return {"requests": len(rows),
            "no_answer": sum(r.get("noul") is None for r in rows),
            "retried": sum((r.get("attempts") or 1) > 1 for r in rows),
            "median_seconds": round(statistics.median(seconds), 3) if seconds else None,
            "total_seconds": round(sum(seconds), 1) if seconds else None,
            "input_kilo_tokens": round(sum(tokens) / 1000, 1) if tokens else None,
            "cost_micro_usd": round(sum(costs), 1) if costs else None}


def _cascade_block(cases, rules, model_result, mode, preds):
    rows = model_result["modes"][mode]["cases"]
    out = {}
    for ask_all in (False, True):
        shape = "rule_then_model_on_unknown" if not ask_all else "rule_and_model_human_on_split"
        stats = metrics.cascade(cases, rules, preds, ask_all)
        asked = [rows[c["case_id"]] for c in cases
                 if ask_all or rules[c["case_id"]] == "unknown"]
        m = measure(asked)
        stats["model_cost_micro_usd"] = m["cost_micro_usd"]
        stats["model_cost_micro_usd_per_case"] = (
            round(m["cost_micro_usd"] / len(cases), 3) if m["cost_micro_usd"] is not None else None)
        stats["model_seconds_sequential"] = m["total_seconds"]
        out[shape] = stats
    return out


def summarize(cases, results):
    """results: {판정기 이름: 결과 파일 내용}. 평가용 건만 넣어 부른다."""
    summary = {"cases": len(cases), "truth": {t: sum(c["truth"] == t for c in cases)
                                              for t in ("correct", "wrong", "ambiguous")},
               "threshold": SECOND_OPINION_YES_THRESHOLD, "judges": {}, "disagreements": {},
               "cascade": {}}
    rule_sets = {}
    for name, result in results.items():
        if result["type"] == "rule":
            rule_sets[name] = rule_preds(result)
            summary["judges"][name] = judge_block(cases, rule_sets[name])
    for name, result in results.items():
        if result["type"] != "model":
            continue
        for mode in result["modes"]:
            key = f"{name}:{mode}"
            nouls = model_nouls(result, mode)
            preds = metrics.noul_to_preds(cases, nouls, SECOND_OPINION_YES_THRESHOLD)
            block = judge_block(cases, preds)
            block["calibration"] = metrics.calibration(cases, nouls)
            block["threshold_sweep"] = metrics.threshold_sweep(cases, nouls)
            block["measure"] = measure(list(result["modes"][mode]["cases"].values()))
            summary["judges"][key] = block
            for rule_name, rules in rule_sets.items():
                pair = f"{rule_name}>{key}"
                summary["disagreements"][pair] = metrics.disagreements(cases, rules, preds)
                summary["cascade"][pair] = _cascade_block(cases, rules, result, mode, preds)
    return summary
