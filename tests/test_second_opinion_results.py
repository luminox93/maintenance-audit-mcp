"""실제 모델로 돌린 결과 파일의 꼴과 요약 수를 건별 값과 대조한다.

대상: 로컬 Laya(second_opinion_results.json), OpenRouter Jev(second_opinion_results_jev.json).

결과 파일은 사람이 실제 서버로 만든 기록이다. 요약 수를 손으로 고치거나 건별 값과
어긋나게 바꾸면 이 시험이 잡는다.
"""

import importlib.util
import json
from pathlib import Path

import pytest

from maintenance_audit.constants import SECOND_OPINION_PATH, SECOND_OPINION_QUESTION
from maintenance_audit.pipeline.second_opinion import build_request_body

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "data" / "fixtures"
RESULTS_FILES = ["second_opinion_results.json", "second_opinion_results_jev.json"]
JEV_PATH = FIXTURES / "second_opinion_results_jev.json"
DEMO_PATH = ROOT / "data" / "fixtures" / "demo_results.json"


def _load_script():
    spec = importlib.util.spec_from_file_location(
        "run_second_opinion", ROOT / "scripts" / "run_second_opinion.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module", params=RESULTS_FILES)
def results(request):
    return json.loads((FIXTURES / request.param).read_text(encoding="utf-8"))


def test_conditions_and_server_recorded(results):
    conditions = results["conditions"]
    assert conditions["endpoint"] == SECOND_OPINION_PATH
    assert conditions["question_type"] == "noul"
    assert results["server"]["response_model"]
    assert [a["id"] for a in results["attempts"]] == list(_load_script().ATTEMPTS)


def test_rule_side_matches_pipeline_counts(results):
    """규칙 쪽 판정은 저장소 파이프라인 요약(close 10, 검사 통과 5·실패 5)과 같아야 한다."""
    pipeline = json.loads(DEMO_PATH.read_text(encoding="utf-8"))["pipeline"]
    baseline = results["attempts"][0]
    via_pipeline = [r for r in baseline["drafts"] if r["path"] == "pipeline_check"]
    assert len(via_pipeline) == results["conditions"]["judge_close"] == pipeline["judge"]["close"]
    assert sum(r["rule_correct"] for r in via_pipeline) == pipeline["check"]["passed"]


def test_each_row_is_consistent(results):
    """건별로 runs 개수·stable·noul·모델 판단·일치 여부가 서로 맞는다."""
    threshold = results["conditions"]["yes_threshold"]
    for attempt in results["attempts"]:
        for row in attempt["drafts"]:
            assert len(row["runs"]) == results["conditions"]["repeats"]
            assert row["noul"] == row["runs"][0]
            assert row["stable"] == (len(set(row["runs"])) == 1)
            assert row["rule_correct"] == (not row["rule_failures"])
            yes = row["noul"] >= threshold
            assert row["model_says_correct"] == ((not yes) if attempt["inverted"] else yes)
            assert row["agrees_with_rule"] == (row["model_says_correct"] == row["rule_correct"])


def test_summary_recounts_from_rows(results):
    summarize = _load_script().summarize
    for attempt in results["attempts"]:
        assert len(attempt["drafts"]) == results["conditions"]["drafts"]
        assert attempt["summary"] == summarize(attempt["drafts"])


def test_criteria_goes_into_question_only_when_given():
    plain = build_request_body("m", {"a": 1}, "Is it?")
    assert "criteria" not in plain["questions"][SECOND_OPINION_QUESTION]
    with_criteria = build_request_body("m", {"a": 1}, "Is it?", {"true": "x", "false": "y"})
    assert with_criteria["questions"][SECOND_OPINION_QUESTION]["criteria"] == {
        "true": "x", "false": "y"}


def test_jev_detection_and_measure_recount():
    """Jev 결과: 잡은 수·잘못 잡은 수를 건별 값에서 다시 세고, 요청 수·비용이 조건과 맞는다."""
    jev = json.loads(JEV_PATH.read_text(encoding="utf-8"))
    script = _load_script()
    conditions = jev["conditions"]
    assert jev["server"]["provider"] and jev["server"]["response_model"]
    total_cost = 0.0
    for attempt in jev["attempts"]:
        assert attempt["detection"] == script.detection(attempt["drafts"])
        measure = attempt["measure"]
        assert measure["requests"] == conditions["drafts"] * conditions["repeats"]
        assert measure["median_seconds"] > 0 and measure["input_tokens"] > 0
        total_cost += measure["cost_micro_usd"]
    assert 0 < total_cost < 1_000_000  # 1달러 미만


def test_key_is_read_from_file_or_env(tmp_path):
    """키는 --key-file이 먼저, 없으면 환경 변수. 빈 파일이면 None."""
    read_key = _load_script().read_key
    key_file = tmp_path / "key"
    key_file.write_text("from-file\n", encoding="utf-8")
    env = {"SECOND_OPINION_API_KEY": "from-env"}
    assert read_key(str(key_file), env) == "from-file"
    assert read_key(None, env) == "from-env"
    assert read_key(None, {}) is None
    key_file.write_text("", encoding="utf-8")
    assert read_key(str(key_file), env) is None
