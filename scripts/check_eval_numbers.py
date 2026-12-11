"""docs/evaluation.md와 README.md에 적힌 평가 수치를 결과 파일에서 다시 센 값과 견준다.

사용: python scripts/check_eval_numbers.py   (어긋남이 있으면 줄마다 찍고 1로 끝난다)
- 비율은 건수(분자/분모)에서 한 번만 반올림한 글자(metrics.percent_text)와 같아야 한다.
- 표(2·4~10절)는 칸마다, 본문 문장의 비율은 check_eval_claims.py, 건수는 check_eval_counts.py로 본다. 두 문서의 '숫자%' 가운데 어느 확인에도 들지 않은 것이 있으면 실패다.
- 페이지 8절의 비율은 check_demo_eval.py가 같은 방식으로 본다.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from maintenance_audit.constants import SECOND_OPINION_YES_THRESHOLD  # noqa: E402
from maintenance_audit.evalset import metrics  # noqa: E402
from maintenance_audit.evalset.build import load_cases  # noqa: E402
from maintenance_audit.evalset.report import model_nouls, summarize  # noqa: E402

DATA = ROOT / "data" / "fixtures" / "evalset"
DOC = ROOT / "docs" / "evaluation.md"
README = ROOT / "README.md"
JUDGES = ("strict", "normalized", "laya:baseline", "laya:two_lines", "jev:baseline", "jev:two_lines")
MODEL_JUDGES = JUDGES[2:]
DIFFICULTY = {"쉬움": "easy", "보통": "medium", "어려움": "hard"}
SWEEP_ROWS = (0.2, 0.3, 0.5, 0.7, 0.9)
PARTIAL_TABLES = {(8, 0), (9, 0)}   # 갈림 표는 묶음 8개 중 6개, 짜임 표는 16줄 중 6줄만 싣는다
PERCENT_RE = re.compile(r"\d+(?:\.\d+)?%")
FRACTION_RE = re.compile(r"(\d+(?:\.\d)?%) ?\((\d+)/(\d+)\)")
# 결과 파일로 다시 셀 수 없는 수: 까닭을 함께 적는다.
UNCHECKED = (
    ("약 50%", "구간 표(7절)를 말로 줄인 어림"),
    ("잡은 비율 96.4%, 잘못 잡은 비율 41.1%", "자료 낱말을 바꾸기 전 묶음의 한 번 실행, 결과 파일을 두지 않음"),
)

P = metrics.percent_text


def _load():
    all_cases = load_cases(DATA / "cases.jsonl")
    cases = [c for c in all_cases if c["split"] == "eval"]
    results = {}
    for path in sorted(DATA.glob("results_*.json")):
        result = json.loads(path.read_text(encoding="utf-8"))
        results[result["judge"]] = result
    return all_cases, cases, results, summarize(cases, results)


def _preds(results, cases, name, threshold=SECOND_OPINION_YES_THRESHOLD):
    judge, _, mode = name.partition(":")
    if not mode:
        return {cid: row["prediction"] for cid, row in results[judge]["cases"].items()}
    return metrics.noul_to_preds(cases, model_nouls(results[judge], mode), threshold)


def _recall(r):
    return P(r["caught"], r["wrong_total"])


def _false(r):
    return P(r["false_alarm"], r["correct_total"])


def _sections(text):
    """'## N.' 머리마다 그 절의 표들(줄 번호, 칸 목록)."""
    out, number, table = {}, None, None
    for index, line in enumerate(text.splitlines(), 1):
        head = re.match(r"## (\d+)\.", line)
        if head:
            number = int(head.group(1))
            out[number], table = [], None
        elif line.startswith("|") and number is not None:
            if table is None:
                table = []
                out[number].append(table)
            cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
            if not set("".join(cells)) <= set("-: "):
                table.append((index, cells))
        else:
            table = None
    return {n: [t[1:] for t in tables] for n, tables in out.items()}   # 머리 줄 뺌


def expected_rows(all_cases, cases, results, s):
    """절 번호 → 표 차례 → {첫 칸: 칸 목록}."""
    j = s["judges"]
    t4 = {}
    for name in JUDGES:
        o, a = j[name]["overall"], j[name]["ambiguous"]
        t4[name] = [name, f"{_recall(o)} ({o['caught']}/{o['wrong_total']})",
                    P(o["caught"] + o["unknown_on_wrong"], o["wrong_total"]),
                    f"{_false(o)} ({o['false_alarm']}/{o['correct_total']})",
                    P(o["caught"], o["caught"] + o["false_alarm"]),
                    f"{o['unknown_on_wrong']}/{o['unknown_on_correct']}",
                    f"{a['correct']}·{a['wrong']}·{a['unknown']}"]
    kinds = [k for k, r in j["strict"]["by_kind"].items() if r["wrong_total"]]
    t5 = {k: [k, str(j["strict"]["by_kind"][k]["wrong_total"])]
          + [_recall(j[n]["by_kind"][k]) for n in JUDGES] for k in kinds}
    variants = [v for v, r in j["strict"]["by_variant"].items() if r["correct_total"]]
    t6a = {v: [v, str(j["strict"]["by_variant"][v]["correct_total"])]
           + [_false(j[n]["by_variant"][v]) for n in JUDGES] for v in variants}
    t6b = {label: [label, str(j["strict"]["by_difficulty"][key]["wrong_total"])]
           + [f"{_recall(j[n]['by_difficulty'][key])} / {_false(j[n]['by_difficulty'][key])}" for n in JUDGES]
           for label, key in DIFFICULTY.items()}
    t7a = {}
    for i, b in enumerate(j[MODEL_JUDGES[0]]["calibration"]):
        label = f"{b['low']}~{b['high']}"
        t7a[label] = [label] + [f"{c['n']}건, {P(c['actually_correct'], c['n'])}"
                                for c in (j[n]["calibration"][i] for n in MODEL_JUDGES)]
    t7b = {}
    for th in SWEEP_ROWS:
        rows = [metrics.rates(cases, _preds(results, cases, n, th)) for n in MODEL_JUDGES]
        t7b[str(th)] = [str(th)] + [f"{_recall(r)} / {_false(r)}" for r in rows]
    t8 = {pair: [pair] + [str(d[k]) for k in ("both_judged", "disagree", "rule_right", "model_right", "ambiguous")]
          for pair, d in s["disagreements"].items()}
    counts = _counts_module()
    return {2: [counts.truth_table(all_cases)], 4: [t4], 5: [t5], 6: [t6a, t6b], 7: [t7a, t7b], 8: [t8],
            9: [counts.cascade_table(s)], 10: [counts.cost_table(results)]}


def check_tables(text, all_cases, cases, results, s, problems):
    """표 칸을 견주고, 확인한 줄 번호를 돌려준다."""
    covered = set()
    found = _sections(text)
    for number, tables in expected_rows(all_cases, cases, results, s).items():
        for order, want in enumerate(tables):
            got = found.get(number, [])
            rows = got[order] if order < len(got) else []
            for index, cells in rows:
                key = cells[0] if cells[0] in want else " ".join(cells[:2])   # 9절은 첫 두 칸이 열쇠
                if key not in want:
                    problems.append(f"evaluation.md {index}줄: 다시 센 값에 없는 행 '{key}'")
                elif cells != want[key]:
                    problems.append(f"evaluation.md {index}줄: {cells} ≠ 다시 센 값 {want[key]}")
                covered.add(index)
            if len(rows) != len(want) and not ((number, order) in PARTIAL_TABLES and rows):
                problems.append(f"evaluation.md {number}절 표 {order + 1}: 행 {len(rows)}개, 다시 센 값 {len(want)}개")
    return covered


def _counts_module():
    import check_eval_counts   # 건수 문장과 2·9·10절 표(이 파일을 250줄 아래로 두려고 나눔)
    return check_eval_counts


def _claims(all_cases, cases, results, s):
    from check_eval_claims import claims   # 본문 문장 목록(이 파일을 250줄 아래로 두려고 나눔)
    doc, readme = claims(cases, results, s, _preds)
    count_doc, count_readme = _counts_module().count_claims(all_cases, cases, results, s)
    return doc + count_doc, readme + count_readme


def check_text(name, text, claim_list, covered_lines, problems):
    spans = []
    for needle in claim_list:
        at = text.find(needle)
        if at < 0:
            problems.append(f"{name}: 다시 센 값의 문장이 없음: {needle}")
        else:
            spans.append((at, at + len(needle)))
    for needle, _reason in UNCHECKED:
        spans += [(m.start(), m.end()) for m in re.finditer(re.escape(needle), text)]
    for m in FRACTION_RE.finditer(text):
        if m.group(1) != P(int(m.group(2)), int(m.group(3)), m.group(1).count(".")):
            problems.append(f"{name}: '{m.group(0)}'은 분수를 한 번 반올림한 값이 아님")
    for m in PERCENT_RE.finditer(text):
        line = text.count("\n", 0, m.start()) + 1
        if line in covered_lines or any(a <= m.start() < b for a, b in spans):
            continue
        problems.append(f"{name} {line}줄: 확인하지 않은 비율 '{m.group(0)}'")


def check_all():
    all_cases, cases, results, s = _load()
    problems = []
    doc, readme = DOC.read_text(encoding="utf-8"), README.read_text(encoding="utf-8")
    covered = check_tables(doc, all_cases, cases, results, s, problems)
    doc_claims, readme_claims = _claims(all_cases, cases, results, s)
    check_text("evaluation.md", doc, doc_claims, covered, problems)
    check_text("README.md", readme, readme_claims, set(), problems)
    return problems


def main():
    problems = check_all()
    for line in problems:
        print(line)
    print(f"평가 수치 확인: 어긋남 {len(problems)}건")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
