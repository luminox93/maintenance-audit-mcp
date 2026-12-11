"""데모 페이지 평가 절 확인: 표·사실 줄·표본 보기가 summary.json·cases.jsonl·결과 파일과 같은지 본다.

check_demo_page.py가 부른다. 실행 환경(Pyodide) 없이도 보이는 탭이라 온라인·오프라인 어느 쪽에서도 된다.
경계값 슬라이더는 움직인 뒤 보이는 값을 결과 파일에서 직접 다시 센 값과 견준다.
"""

import json
from pathlib import Path

from eval_page_data import EVALSET_DIR, JUDGE_ORDER, eval_page_data
from maintenance_audit.evalset.metrics import cascade, noul_to_preds, percent_text, rates

ANSWER_TEXT = {"correct": "맞음", "wrong": "틀림", "unknown": "판단 못 함"}
SWEEP_POINTS = (("jev:two_lines", "0.3"), ("jev:two_lines", "0.8"), ("laya:baseline", "0.65"))


def _cases_by_id():
    lines = Path(EVALSET_DIR / "cases.jsonl").read_text(encoding="utf-8").splitlines()
    return {c["case_id"]: c for c in (json.loads(line) for line in lines if line.strip())}


def _result_answer(name, case_id, threshold):
    """결과 파일을 직접 읽어 답을 낸다(페이지에 넣은 값과 따로 대조)."""
    judge, _, mode = name.partition(":")
    result = json.loads((EVALSET_DIR / f"results_{judge}.json").read_text(encoding="utf-8"))
    if not mode:
        return result["cases"][case_id]["prediction"]
    return "correct" if result["modes"][mode]["cases"][case_id]["noul"] >= threshold else "wrong"


def _recount(name, cases, threshold):
    """결과 파일에서 직접 센 '잡은 비율 (분자/분모)'·'잘못 잡은 비율 (분자/분모)' 글자. 건수에서 한 번만 반올림."""
    wrong = [cid for cid, case in cases.items() if case["split"] == "eval" and case["truth"] == "wrong"]
    right = [cid for cid, case in cases.items() if case["split"] == "eval" and case["truth"] == "correct"]
    judge, _, mode = name.partition(":")
    result = json.loads((EVALSET_DIR / f"results_{judge}.json").read_text(encoding="utf-8"))
    rows = result["modes"][mode]["cases"] if mode else result["cases"]
    said_wrong = {cid for cid, row in rows.items()
                  if (row["noul"] < threshold if mode else row["prediction"] == "wrong")}
    caught, false = len(said_wrong & set(wrong)), len(said_wrong & set(right))
    return (f"{percent_text(caught, len(wrong))} ({caught}/{len(wrong)})",
            f"{percent_text(false, len(right))} ({false}/{len(right)})")


def _table_rows(c, selector):
    return c.js(f"Array.from(document.querySelectorAll({json.dumps(selector + ' tbody tr')}))"
                ".map(tr => Array.from(tr.children).map(td => td.textContent))")


def check_eval(c):
    data = eval_page_data()
    summary = json.loads((EVALSET_DIR / "summary.json").read_text(encoding="utf-8"))
    cases = _cases_by_id()
    rows = _table_rows(c, "#eval-judges")
    recount = {name: _recount(name, cases, summary["threshold"]) for name in JUDGE_ORDER}
    want = [(name, *recount[name]) for name in JUDGE_ORDER]
    got = [tuple(r[:3]) for r in rows]
    c.expect("평가 절 판정기 표 비율 = 결과 파일에서 센 분수를 한 번 반올림", got == want, str(got))
    b = summary["cascade"][data["cascade_pair"]]["rule_and_model_human_on_split"]
    facts = c.js("document.getElementById('eval-facts').textContent")
    jb, jt = recount["jev:baseline"][0].split(" ")[0], recount["jev:two_lines"][0].split(" ")[0]
    c.expect(f"평가 절 사실 줄 Jev 잡은 비율 {jb}·{jt}", jb in facts and jt in facts, facts)
    needle = f"놓친 틀림은 {summary['truth']['wrong']}건 중 {b['missed_wrong']}건, 사람 검토는 {b['human_review']}건"
    c.expect(f"평가 절 사실 줄 '{needle}'", needle in facts, facts)
    shapes = _table_rows(c, "#eval-shapes")
    c.expect("평가 절 짜임 표 A·B", [r[0] for r in shapes] == ["A", "B"]
             and shapes[1][2] == f"{b['human_review']}", str(shapes))
    for kind in data["kinds"]:
        c.js(f"(function () {{ var s = document.getElementById('eval-kind'); s.value = {json.dumps(kind['kind'])};"
             "s.dispatchEvent(new Event('change', { bubbles: true })); return true; })()")
        shown = c.js("Array.from(document.querySelectorAll('#eval-samples [data-case]'))"
                     ".map(a => [a.dataset.case, a.querySelector('.eval-text').textContent])")
        ok = len(shown) == min(data["samples_per_kind"], kind["count"]) and all(
            cases[cid]["kind"] == kind["kind"] and cases[cid]["split"] == "eval" and cases[cid]["text"] == text
            for cid, text in shown)
        c.expect(f"평가 절 표본 {kind['kind']} {len(shown)}건 = cases.jsonl", ok, str(shown)[:300])
    cid = data["samples"][-1]["case_id"]
    answers = _table_rows(c, f'#eval-samples [data-case="{cid}"] div.scroll:last-of-type table')
    want = [[name, ANSWER_TEXT[_result_answer(name, cid, summary["threshold"])]] for name in JUDGE_ORDER]
    c.expect(f"평가 절 {cid} 판정기별 답 = 결과 파일", [r[:2] for r in answers] == want, str(answers))


def _sweep_expected(cases, name, threshold):
    """결과 파일을 직접 읽어 경계값 하나의 보일 글자를 다시 센다(페이지에 넣은 표와 따로)."""
    eval_cases = [case for case in cases.values() if case["split"] == "eval"]
    judge, _, mode = name.partition(":")
    rows = json.loads((EVALSET_DIR / f"results_{judge}.json").read_text(encoding="utf-8"))["modes"][mode]["cases"]
    rules = json.loads((EVALSET_DIR / "results_normalized.json").read_text(encoding="utf-8"))["cases"]
    preds = noul_to_preds(eval_cases, {cid: rows[cid]["noul"] for cid in rows}, threshold)
    r = rates(eval_cases, preds)
    b = cascade(eval_cases, {cid: row["prediction"] for cid, row in rules.items()}, preds, ask_all=True)
    return {"recall": f"{percent_text(r['caught'], r['wrong_total'])} ({r['caught']}건)",
            "false_alarm": f"{percent_text(r['false_alarm'], r['correct_total'])} ({r['false_alarm']}건)",
            "human_review": f"{b['human_review']}건", "missed_wrong": f"{b['missed_wrong']}건"}


def check_sweep(c):
    cases = _cases_by_id()
    c.js("Demo.selectTab('eval'); true")
    for name, threshold in SWEEP_POINTS:
        shown = c.js("(function () { var s = document.getElementById('sweep-judge'); s.value = " + json.dumps(name) + ";"
                     "s.dispatchEvent(new Event('change')); var r = document.getElementById('sweep-threshold');"
                     "r.value = " + json.dumps(threshold) + "; r.dispatchEvent(new Event('input'));"
                     "return Object.fromEntries(Array.from(document.querySelectorAll('#sweep-out [data-out]'))"
                     ".map(d => [d.dataset.out, d.textContent])); })()")
        want = _sweep_expected(cases, name, float(threshold))
        got = {k: shown.get(k) for k in want}
        c.expect(f"평가 경계값 {name} {threshold} → 결과 파일에서 다시 센 값", got == want, f"{got} ≠ {want}")
