"""판정·검사 파이프라인 시험. 기대 결과는 만들기 약속 8절, 심은 틀림은 planted.json."""

import pytest

from maintenance_audit.constants import CLOSE_TEXT_SEPARATOR, VERDICT_CLOSE
from maintenance_audit.pipeline.check import check
from maintenance_audit.pipeline.close_text import expected_fields
from maintenance_audit.pipeline.judge import judge
from maintenance_audit.pipeline.run import run_pipeline


@pytest.fixture
def decisions(conn):
    return judge(conn)


def test_run_matches_contract(generated, tmp_path):
    """약속 8절 수치 전체. 단계 사이 넘김(통과 건만 실행 등)이 틀리면 깨진다."""
    summary, _ = run_pipeline(generated["db"], build_dir=tmp_path)
    assert summary["drafts"] == 12
    assert summary["judge"] == {"close": 10, "hold": 2}
    assert (summary["check"]["passed"], summary["check"]["failed"]) == (5, 5)
    assert summary["executed"] == 5
    assert summary["post_check"] == {"wrong_executions": 0}
    assert summary["without_check"] == {"executed": 10, "wrong_executions": 5}


def test_judge_holds_match_planted(decisions, planted):
    """보류 건과 이유가 심은 정답과 같다. 재발 쪽(앞·뒤 요청)을 바꿔 읽으면 깨진다."""
    holds = sorted((d["request_id"], tuple(d["reasons"])) for d in decisions
                   if d["verdict"] != VERDICT_CLOSE)
    expected = sorted((h["request_id"], (h["reason"],)) for h in planted["judge_holds"])
    assert holds == expected


def test_check_catches_every_planted_wrong_text(generated, decisions, planted):
    """틀린 문구 5건을 모두, 맞는 틀림 코드 하나씩으로 잡는다.
    정정 기록을 반영해야만 맞는 초안은 통과해야 한다(정정 무시하면 깨짐)."""
    results = {r["request_id"]: r for r in check(generated["db"], decisions, opinion=False)}
    for wrong in planted["wrong_close_texts"]:
        assert results[wrong["request_id"]]["failures"] == [wrong["kind"]]
    wrong_ids = {w["request_id"] for w in planted["wrong_close_texts"]}
    passed = {rid for rid, r in results.items() if r["passed"]}
    assert passed == set(results) - wrong_ids
    assert planted["correction_dependent_draft"] in passed


def test_check_ignores_draft_text_in_decisions(generated, conn, decisions, planted):
    """검사는 판정 결과의 문구를 믿지 않는다. 판정 쪽에 맞는 문구를 넣어도 원자료(close_draft) 기준으로 실패한다."""
    wrong = planted["wrong_close_texts"][0]
    correct_text = CLOSE_TEXT_SEPARATOR.join(expected_fields(conn, wrong["request_id"]))
    forged = [dict(d, draft_text=correct_text) if d["request_id"] == wrong["request_id"] else d
              for d in decisions]
    results = {r["request_id"]: r for r in check(generated["db"], forged, opinion=False)}
    assert not results[wrong["request_id"]]["passed"]
    assert results[wrong["request_id"]]["failures"] == [wrong["kind"]]
