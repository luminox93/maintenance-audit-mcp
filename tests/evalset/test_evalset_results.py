"""결과 파일 꼴, 규칙 결과 재현, 요약·그림 재계산. 모델 결과 파일은 실제 실행 기록이라 다시 돌리지 않는다."""

import json
from pathlib import Path

import pytest

from maintenance_audit.constants import EVAL_BUDGET_USD, EVAL_MAX_CONCURRENCY, EVALSET_DIR
from maintenance_audit.evalset.build import load_cases
from maintenance_audit.evalset.figures import PERCENT_LAYOUT, figure_specs
from maintenance_audit.evalset.model_judge import MODES
from maintenance_audit.evalset.report import measure, summarize
from maintenance_audit.evalset.rules import RULE_JUDGES
from maintenance_audit.svg_bars import render_bar_svg

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / EVALSET_DIR
RULE_FILES = ["results_strict.json", "results_normalized.json"]
MODEL_FILES = ["results_laya.json", "results_jev.json"]


def _read(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def eval_cases():
    return [c for c in load_cases(DATA / "cases.jsonl") if c["split"] == "eval"]


@pytest.fixture(scope="module")
def results():
    return {r["judge"]: r for r in (_read(n) for n in RULE_FILES + MODEL_FILES)}


@pytest.mark.parametrize("name", RULE_FILES)
def test_rule_results_reproduce(eval_cases, name):
    result = _read(name)
    judge = RULE_JUDGES[result["judge"]]
    assert set(result["cases"]) == {c["case_id"] for c in eval_cases}
    for case in eval_cases:
        prediction, reasons = judge(case)
        assert result["cases"][case["case_id"]] == {"prediction": prediction, "reasons": reasons}


@pytest.mark.parametrize("name", MODEL_FILES)
def test_model_result_shape(eval_cases, name):
    result = _read(name)
    ids = {c["case_id"] for c in eval_cases}
    assert result["type"] == "model" and result["split"] == "eval"
    assert result["conditions"]["max_concurrency"] <= EVAL_MAX_CONCURRENCY
    assert set(result["modes"]) == set(MODES)
    for mode, block in result["modes"].items():
        assert block["question"] == MODES[mode][1]
        assert set(block["cases"]) == ids
        for row in block["cases"].values():
            assert row["noul"] is None or 0.0 <= row["noul"] <= 1.0
        assert block["measure"] == measure(list(block["cases"].values()))


def test_paid_model_cost_within_budget():
    jev = _read("results_jev.json")
    total = sum(b["measure"]["cost_micro_usd"] or 0 for b in jev["modes"].values()) / 1e6
    assert 0 < total <= EVAL_BUDGET_USD


def test_summary_equals_recomputation(eval_cases, results):
    assert summarize(eval_cases, results) == _read("summary.json")


def test_figures_equal_fresh_render():
    for filename, title, items in figure_specs(_read("summary.json")):
        written = (ROOT / "docs" / "media" / filename).read_text(encoding="utf-8")
        assert written == render_bar_svg(title, items, PERCENT_LAYOUT), filename
