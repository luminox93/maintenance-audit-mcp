"""데모 페이지 평가 절 확인: 표·사실 줄·표본 보기가 summary.json·cases.jsonl·결과 파일과 같은지 본다.

check_demo_page.py가 부른다. 실행 환경(Pyodide) 없이도 보이는 절이라 온라인·오프라인 어느 쪽에서도 된다.
"""

import json
from pathlib import Path

from eval_page_data import EVALSET_DIR, JUDGE_ORDER, eval_page_data

ANSWER_TEXT = {"correct": "맞음", "wrong": "틀림", "unknown": "판단 못 함"}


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


def _table_rows(c, selector):
    return c.js(f"Array.from(document.querySelectorAll({json.dumps(selector + ' tbody tr')}))"
                ".map(tr => Array.from(tr.children).map(td => td.textContent))")


def check_eval(c):
    data = eval_page_data()
    summary = json.loads((EVALSET_DIR / "summary.json").read_text(encoding="utf-8"))
    rows = _table_rows(c, "#eval-judges")
    want = [(name, f"{summary['judges'][name]['overall']['recall'] * 100:.1f}%") for name in JUDGE_ORDER]
    got = [(r[0], r[1].split(" ")[0]) for r in rows]
    c.expect("평가 절 판정기 표 = summary.json 잡은 비율", got == want, str(got))
    b = summary["cascade"][data["cascade_pair"]]["rule_and_model_human_on_split"]
    facts = c.js("document.getElementById('eval-facts').textContent")
    needle = f"놓친 틀림은 {summary['truth']['wrong']}건 중 {b['missed_wrong']}건, 사람 검토는 {b['human_review']}건"
    c.expect(f"평가 절 사실 줄 '{needle}'", needle in facts, facts)
    shapes = _table_rows(c, "#eval-shapes")
    c.expect("평가 절 짜임 표 A·B", [r[0] for r in shapes] == ["A", "B"]
             and shapes[1][2] == f"{b['human_review']}", str(shapes))
    cases = _cases_by_id()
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
