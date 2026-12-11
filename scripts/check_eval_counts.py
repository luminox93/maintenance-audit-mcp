"""check_eval_numbers.py가 쓰는 건수 확인: 본문·README 문장 속 건수와 2·9·10절 표.

비율은 check_eval_claims.py가 본다. 여기서는 건수·비용·시간을 결과 파일과 cases.jsonl에서 다시 센다.
문서 본문을 고치면 여기 문장도 같이 고친다. 문장이 문서에 그대로 없으면 확인이 실패한다.
"""

from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from maintenance_audit.evalset import metrics
from maintenance_audit.evalset.report import measure, model_nouls

P = metrics.percent_text
TRUTH_ROWS = (("correct", "맞음"), ("wrong", "틀림"), ("ambiguous", "애매"))
CASCADE_ROWS = (("normalized>jev:two_lines", "A"), ("normalized>jev:two_lines", "B"),
                ("normalized>jev:baseline", "B"), ("strict>jev:two_lines", "A"),
                ("strict>jev:two_lines", "B"), ("normalized>laya:two_lines", "B"))
SHAPES = {"A": "rule_then_model_on_unknown", "B": "rule_and_model_human_on_split"}
MODEL_ROWS = (("laya", "Laya {version}(로컬, `mps`)"), ("jev", "Jev(OpenRouter)"))
HOURS_IN_WATCH = 24
MODES = ("baseline", "two_lines")


def _round(value, places):
    return Decimal(str(value)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def _dollars(micro, places=4):
    return f"${_round(Decimal(str(micro)) / 10 ** 6, places)}"


def _kinds(cases, truth):
    return sorted({c["kind"] for c in cases if c["truth"] == truth})


def truth_table(all_cases):
    """2절 묶음 표: 첫 칸 → 칸 목록(전체·개발용·평가용)."""
    def counts(keep):
        chosen = [c for c in all_cases if keep(c)]
        return [f"{len(chosen):,}", f"{sum(c['split'] == 'dev' for c in chosen):,}",
                f"{sum(c['split'] == 'eval' for c in chosen):,}"]
    rows = {}
    for truth, label in TRUTH_ROWS:
        kinds = _kinds(all_cases, truth)
        n = sum(c["truth"] == truth for c in all_cases)
        if truth == "wrong":
            label = f"{label}({len(kinds)}종 × {n // len(kinds)})"
        elif truth == "ambiguous":
            label = f"{label}({len(kinds)}종)"
        rows[label] = [label] + counts(lambda c, t=truth: c["truth"] == t)
    rows["합"] = ["합"] + counts(lambda c: True)
    return rows


def cascade_table(s):
    """9절 짜임 표: '규칙 > 모델 짜임' → 칸 목록. 16줄 가운데 문서에 싣는 6줄."""
    rows = {}
    for pair, letter in CASCADE_ROWS:
        d = s["cascade"][pair][SHAPES[letter]]
        cost = d["model_cost_micro_usd"]
        rows[f"{pair} {letter}"] = [
            pair, letter, str(d["model_asked"]), str(d["human_review"]), str(d["missed_wrong"]),
            str(d["false_alarm"]), str(d["ambiguous_closed_without_human"]),
            "0(로컬)" if cost is None else _dollars(cost), f"{d['model_seconds_sequential']}초"]
    return rows


def cost_table(results):
    """10절 비용·시간 표: 모델 → 칸 목록. 앞 값은 baseline, 뒤 값은 two_lines."""
    rows = {}
    for judge, label in MODEL_ROWS:
        result = results[judge]
        label = label.format(version=result["server"]["package_version"])
        rows_of = [list(result["modes"][mode]["cases"].values()) for mode in MODES]
        m = [measure(r) for r in rows_of]
        tokens = [_round(Decimal(sum(x["input_tokens"] for x in r)) / 10000, 1) for r in rows_of]
        costs = [x["cost_micro_usd"] for x in m]
        rows[label] = [label, f"{sum(x['requests'] for x in m):,}",
                       f"{m[0]['median_seconds']}초 / {m[1]['median_seconds']}초",
                       f"{tokens[0]}만 / {tokens[1]}만",
                       "0" if None in costs else _dollars(sum(costs))]
    return rows


def _window_boundary(all_cases):
    """window_boundary 건의 경계 재발(같은 로봇·같은 증상)이 발행 뒤 감시 시간 안인 건."""
    chosen = [c for c in all_cases if c["kind"] == "window_boundary"]
    inside = []
    for case in chosen:
        record = case["record"]
        opened = datetime.fromisoformat(record["opened_at"])
        limit = opened + timedelta(hours=HOURS_IN_WATCH * record["watch_days"])
        last = max(datetime.fromisoformat(t["occurred_at"]) for t in case["context"]["later_tickets"]
                   if t["equipment_id"] == record["equipment_id"] and t["text"] == f"{record['symptom']} 알림")
        if last <= limit:
            inside.append(case)
    days = {c["record"]["watch_days"] for c in chosen}
    hours = HOURS_IN_WATCH * days.pop() if len(days) == 1 else "감시 기간"
    return len(chosen), inside, hours


def _noul_sentence(cases, nouls, keep, truth, head):
    chosen = [c for c in cases if keep(nouls[c["case_id"]])]
    hit = sum(c["truth"] == truth for c in chosen)
    word = "맞는" if truth == "correct" else "틀린"
    if hit == len(chosen):
        return f"{head} {len(chosen)}건{'은' if truth == 'correct' else '이'} 모두 {word} 문구였다"
    return f"{head} {len(chosen)}건 가운데 {hit}건이 {word} 문구였다"


def count_claims(all_cases, cases, results, s):
    """(evaluation.md 문장 목록, README.md 문장 목록)."""
    j = s["judges"]
    norm = j["normalized"]["overall"]
    wt, n = norm["wrong_total"], s["cases"]
    b = s["cascade"]["normalized>jev:two_lines"]["rule_and_model_human_on_split"]
    split = s["disagreements"]["normalized>jev:two_lines"]["disagree"]
    paraphrase = j["normalized"]["by_variant"]["free_paraphrase"]
    excluded = sum(c["kind"] == "status_title_mismatch" for c in cases)
    total, inside, hours = _window_boundary(all_cases)
    inside_eval = sum(c["split"] == "eval" for c in inside)
    jb, jt = model_nouls(results["jev"], "baseline"), model_nouls(results["jev"], "two_lines")
    runs = [measure(list(results[m]["modes"][q]["cases"].values())) for m, _ in MODEL_ROWS for q in MODES]
    retried, no_answer = sum(r["retried"] for r in runs), sum(r["no_answer"] for r in runs)
    sizes = {t: sum(c["truth"] == t for c in all_cases) for t, _ in TRUTH_ROWS}
    doc = [
        f"닫는 문구 {len(all_cases):,}건(평가용 {n:,}건)으로",
        f"놓친 틀림은 {wt}건 중 {b['missed_wrong']}건이다. 대신 사람이 {n:,}건 중 {b['human_review']}건을 본다",
        f"`status_title_mismatch`(평가용 {excluded}건)",
        f"이 다섯 곳의 틀림 {norm['missed']}건을 \"맞음\"으로 통과시켰다",
        f"덧붙인 원인이 증상 낱말과 겹친 {norm['unknown_on_wrong']}건뿐이다",
        f"맞는 문구 {norm['unknown_on_correct']}건(말 바꿔 쓰기 {paraphrase['correct_total']}건 전부, "
        f"사전에 없는 철자 {norm['unknown_on_correct'] - paraphrase['unknown_on_correct']}건)",
        _noul_sentence(cases, jt, lambda v: v >= 0.8, "correct", "값 0.8 이상"),
        _noul_sentence(cases, jb, lambda v: v < 0.2, "wrong", "값 0.2 미만"),
        f"갈린 {split}건은",
        f"`normalized`가 놓친 {norm['missed']}건이 그대로 남는다",
        f"놓친 틀림 {b['missed_wrong']}건이다. 건당 모델 비용은 약 "
        f"{_dollars(b['model_cost_micro_usd_per_case'], 6)}, 사람은 {n:,}건 중 {b['human_review']}건",
        f"실패·다시 시도 {retried}건, 응답 없음 {no_answer}건",
        f"{total}건 가운데 {total - len(inside)}건은 발행 뒤 {hours}시간을 넘는다. "
        f"발행이 22:00 뒤인 {len(inside)}건(평가용 {inside_eval}건)은 {hours}시간 안이다",
    ]
    readme = [
        f"갈린 건만 사람이 보면 놓친 틀림은 {wt}건 중 {b['missed_wrong']}건, 사람 검토는 {b['human_review']}건이다",
        f"닫는 문구 {len(all_cases):,}건(맞음 {sizes['correct']:,}, 틀림 {len(_kinds(all_cases, 'wrong'))}종 "
        f"{sizes['wrong']}, 애매 {sizes['ambiguous']})",
        f"평가용 {n:,}건으로 판정기",
        f"자유 문장에만 있는 틀림 {norm['missed']}건을",
        f"둘이 갈린 건만 사람에게 보내면 놓친 틀림은 {wt}건 중 {b['missed_wrong']}건, 사람 검토는 {b['human_review']}건이다",
    ]
    return doc, readme
