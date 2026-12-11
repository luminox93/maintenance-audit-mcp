"""check_eval_numbers.py가 쓰는 본문 문장 목록. 문장 속 비율·건수를 결과 파일에서 다시 센 값으로 채운다.

문서 본문을 고치면 여기 문장도 같이 고친다. 문장이 문서에 그대로 없으면 확인이 실패한다.
"""

from maintenance_audit.evalset import metrics

P = metrics.percent_text
EXCLUDED_KIND = "status_title_mismatch"


def _rates(cases, results, preds_of, name, keep=None):
    chosen = [c for c in cases if keep is None or keep(c)]
    return metrics.rates(chosen, preds_of(results, cases, name))


def claims(cases, results, s, preds_of):
    """(evaluation.md 문장 목록, README.md 문장 목록)."""
    j = s["judges"]
    norm = j["normalized"]["overall"]
    jt, jb = j["jev:two_lines"]["overall"], j["jev:baseline"]["overall"]
    b = s["cascade"]["normalized>jev:two_lines"]["rule_and_model_human_on_split"]
    wt = norm["wrong_total"]
    jt_recall, jt_false = P(jt["caught"], wt), P(jt["false_alarm"], jt["correct_total"])
    split_cases = s["cases"]
    lt = j["laya:two_lines"]["overall"]
    full_kinds = [k for k, r in j["normalized"]["by_kind"].items() if r["wrong_total"] and r["caught"] == r["wrong_total"]]
    keep = lambda c: c["kind"] != EXCLUDED_KIND  # noqa: E731
    norm_x = _rates(cases, results, preds_of, "normalized", keep)
    jt_x = _rates(cases, results, preds_of, "jev:two_lines", keep)
    doc = [
        f"틀린 문구 {P(norm['missed'], wt)}({norm['missed']}/{wt})를 \"맞음\"으로 통과시켰다",
        f"틀린 문구 {jt_recall}를 잡지만 맞는 문구 {jt_false}도 틀렸다고 했다",
        f"개발용 {P(600, 2000, 0)}는",
        "`jev:two_lines`가 가장 낮은 곳은 `same_event_split` "
        + P(j["jev:two_lines"]["by_kind"]["same_event_split"]["caught"],
            j["jev:two_lines"]["by_kind"]["same_event_split"]["wrong_total"]) + "다",
        f"사람은 {split_cases:,}건 중 {b['human_review']}건({P(b['human_review'], split_cases)})을 본다",
        "`strict`의 " + P(j["strict"]["by_variant"]["five_separator"]["false_alarm"],
                          j["strict"]["by_variant"]["five_separator"]["correct_total"]) + "는 판단 못 함이 많아서다",
        f"`normalized`의 잡은 비율 {P(1, 1)}({len(full_kinds)}종)과 잘못 잡음 "
        f"{P(norm['false_alarm'], norm['correct_total'], 0)}는 그 결과다",
        f"`normalized` 잡은 비율 {P(norm['caught'], wt)} → {P(norm_x['caught'], norm_x['wrong_total'])}"
        f"({norm_x['caught']}/{norm_x['wrong_total']})",
        f"`jev:two_lines` {jt_recall} → {P(jt_x['caught'], jt_x['wrong_total'])}"
        f"({jt_x['caught']}/{jt_x['wrong_total']})",
        f"잡은 비율이 {P(jb['caught'], wt)} → {jt_recall}",
        f"모델만 바꾸면 {P(lt['caught'], wt)} → {jt_recall}였다",
        f"잘못 잡은 비율도 {P(jb['false_alarm'], jb['correct_total'])} → {jt_false}로 함께 올랐다",
    ]
    readme = [f"틀린 문구 {jt_recall}를 잡았지만 맞는 문구 {jt_false}도 틀렸다고 했다"]
    return doc, readme
