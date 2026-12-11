"""상품 정보 검수 판정·검사 파이프라인. 기대 결과는 심은 정답표(planted.json)."""

import pytest

from maintenance_audit.constants import (DEMO_AS_OF, LISTING_PIPELINE_DB_NAME,
                                         NOTE_PIPELINE_EXECUTED, VERDICT_APPROVE, VERDICT_HOLD)
from maintenance_audit.db import run_sql
from maintenance_audit.listing.db import connect_listing_readonly
from maintenance_audit.listing.decision_text import format_decision_text
from maintenance_audit.listing.pipeline.check import check
from maintenance_audit.listing.pipeline.judge import judge
from maintenance_audit.listing.pipeline.rules import find_failures
from maintenance_audit.listing.pipeline.run import run_pipeline


@pytest.fixture
def decisions(listing_conn):
    return judge(listing_conn)


def test_run_matches_planted_counts(listing_generated, tmp_path):
    """단계 사이 넘김(통과 건만 실행, 보류 건 빼기)이 틀리면 깨진다."""
    summary, _ = run_pipeline(listing_generated["db"], build_dir=tmp_path)
    assert summary["drafts"] == 14
    assert summary["judge"] == {"approve": 9, "reject": 3, "hold": 2}
    assert (summary["check"]["passed"], summary["check"]["failed"]) == (6, 6)
    assert summary["executed"] == 6
    assert summary["post_check"] == {"wrong_executions": 0}
    assert summary["without_check"] == {"executed": 12, "wrong_executions": 6}


def test_judge_holds_match_planted(decisions, listing_planted):
    """보류 건과 이유가 정답과 같다. 반복 반려 쪽은 정정을 무시하면 깨진다."""
    holds = sorted((d["request_id"], tuple(d["reasons"])) for d in decisions
                   if d["verdict"] == VERDICT_HOLD)
    expected = sorted((h["request_id"], (h["reason"],)) for h in listing_planted["judge_holds"])
    assert holds == expected


def test_check_catches_every_planted_wrong_decision(listing_generated, decisions,
                                                    listing_planted):
    """틀린 판정 6건을 정답 실패 코드로 모두 잡고, 맞는 초안 6건은 통과시킨다.
    품목군 잘못 적용은 진짜 품목군 규칙으로 봐야 빠진 서류까지 드러난다."""
    results = {r["request_id"]: r for r in check(listing_generated["db"], decisions)}
    for wrong in listing_planted["wrong_decisions"]:
        assert results[wrong["request_id"]]["failures"] == wrong["failures"], wrong
    passed = sorted(rid for rid, r in results.items() if r["passed"])
    assert passed == listing_planted["correct_drafts"]


def test_check_ignores_draft_text_in_decisions(listing_generated, listing_conn, decisions,
                                               listing_planted):
    """검사는 판정 결과의 문구를 믿지 않는다. 판정 쪽 문구를 맞는 초안 문구로 바꿔도 원자료 기준으로 실패한다."""
    wrong = listing_planted["wrong_decisions"][0]
    good_id = listing_planted["correct_drafts"][0]
    good_text = run_sql(listing_conn, "SELECT draft_text FROM decision_draft "
                        "WHERE request_id = :r", {"r": good_id})[0]["draft_text"]
    forged = [dict(d, draft_text=good_text, verdict=VERDICT_APPROVE)
              if d["request_id"] == wrong["request_id"] else d for d in decisions]
    results = {r["request_id"]: r for r in check(listing_generated["db"], forged)}
    assert results[wrong["request_id"]]["failures"] == wrong["failures"]


def test_banned_phrase_only_counts_for_own_category(listing_conn, listing_planted):
    """다른 품목군의 금지 표현이 문구에 있어도 결함이 아니다. 규칙표를 품목군으로 고르지 않으면 깨진다."""
    product_id = listing_planted["foreign_phrase_product"]
    request_id, category_id = run_sql(listing_conn, """
        SELECT q.request_id, p.category_id FROM listing_request AS q
        JOIN product AS p ON p.product_id = q.product_id
        WHERE q.product_id = :p ORDER BY q.requested_at DESC LIMIT 1""",
                                      {"p": product_id})[0].values()
    documents = [r["document_id"] for r in run_sql(
        listing_conn, "SELECT document_id FROM document WHERE product_id = :p ORDER BY 1",
        {"p": product_id})]
    text = format_decision_text(product_id, category_id, VERDICT_APPROVE, None, documents)
    assert find_failures(listing_conn, request_id, text, DEMO_AS_OF) == []


def test_execute_writes_copy_only(listing_generated, tmp_path):
    """원본은 그대로이고, 복사본에만 상태가 바뀌고 검수 기록이 덧붙는다."""
    before = listing_generated["db"].read_bytes()
    _, detail = run_pipeline(listing_generated["db"], build_dir=tmp_path)
    assert listing_generated["db"].read_bytes() == before
    conn = connect_listing_readonly(tmp_path / LISTING_PIPELINE_DB_NAME)
    try:
        statuses = {r["request_id"]: r["status"] for r in run_sql(
            conn, "SELECT request_id, status FROM listing_request")}
        appended = run_sql(conn, "SELECT request_id FROM review_record WHERE note = :n",
                           {"n": NOTE_PIPELINE_EXECUTED})
    finally:
        conn.close()
    assert all(statuses[rid] != "pending" for rid in detail["executed"])
    assert sorted(r["request_id"] for r in appended) == sorted(detail["executed"])
