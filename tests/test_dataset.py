"""가짜 자료의 수량·재현성·심은 닫는 문구 초안이 약속대로인지."""

from pathlib import Path

from maintenance_audit.constants import (CLOSE_TEXT_SEPARATOR, DEMO_AS_OF, QUERY_RECURRENCE,
                                         QUERY_WAITING_PARTS, RECURRENCE_WINDOW_DAYS,
                                         format_close_text)
from maintenance_audit.db import run_query, run_sql
from maintenance_audit.sample.output import write_outputs

REPO_FIXTURES = Path(__file__).resolve().parents[1] / "data" / "fixtures"
FIXTURE_FILES = ("source.json", "maintenance_sheet.csv", "planted.json")
CONTRACT_COUNTS = {
    "equipment": 10, "maintenance_request": 40, "part": 15, "part_request": 12,
    "sheet_row": 60, "close_draft": 12, "correction": 3,
}
FIELD_INDEX = {"wrong_equipment": 0, "wrong_symptom": 1, "wrong_action": 2,
               "wrong_part": 3, "wrong_date": 4}

LAST_RECORD_SQL = """
SELECT r.equipment_id, r.symptom, e.action, e.part_id, substr(e.performed_at, 1, 10) AS day
FROM maintenance_request r
JOIN {source} e ON e.request_id = r.request_id
WHERE r.request_id = :id
ORDER BY e.performed_at DESC, e.record_id DESC LIMIT 1
"""


def _expected_text(conn, request_id, source="v_effective_record"):
    row = run_sql(conn, LAST_RECORD_SQL.format(source=source), {"id": request_id})[0]
    return format_close_text(*row.values())


def test_counts_match_contract_and_database(conn, planted):
    counts = planted["counts"]
    assert {k: counts[k] for k in CONTRACT_COUNTS} == CONTRACT_COUNTS
    for table, count in counts.items():
        assert conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == count
    statuses = dict(conn.execute(
        "SELECT status, COUNT(*) FROM maintenance_request GROUP BY status").fetchall())
    assert statuses == {"open": 16, "closed": 24}


def test_generation_is_reproducible_and_committed(generated, tmp_path):
    """같은 seed 값이면 같은 파일. 저장소에 올린 고정 파일도 생성 결과와 같아야 한다."""
    write_outputs(tmp_path, tmp_path / "again.db")
    for name in FIXTURE_FILES:
        fresh = (generated["dir"] / name).read_bytes()
        assert (tmp_path / name).read_bytes() == fresh
        assert (REPO_FIXTURES / name).read_bytes() == fresh


def test_drafts_are_planted_as_declared(conn, planted):
    wrong = {item["request_id"]: item["kind"] for item in planted["wrong_close_texts"]}
    drafts = run_sql(conn, "SELECT request_id, draft_text FROM close_draft")
    for draft in drafts:
        expected = _expected_text(conn, draft["request_id"])
        if draft["request_id"] not in wrong:
            assert draft["draft_text"] == expected, draft
            continue
        got = draft["draft_text"].split(CLOSE_TEXT_SEPARATOR)
        want = expected.split(CLOSE_TEXT_SEPARATOR)
        differing = [i for i in range(5) if got[i] != want[i]]
        assert differing == [FIELD_INDEX[wrong[draft["request_id"]]]], draft


def test_correction_dependent_draft_needs_correction(conn, planted):
    request_id = planted["correction_dependent_draft"]
    draft = conn.execute("SELECT draft_text FROM close_draft WHERE request_id = ?",
                         (request_id,)).fetchone()[0]
    assert draft != _expected_text(conn, request_id, source="maintenance_record")


def test_only_hold_drafts_touch_judge_rules(conn, planted):
    """보류 2건만 재발·대기 부품에 걸리고, 틀린 초안 5건은 판정 규칙을 통과한다."""
    drafts = {r["request_id"] for r in run_sql(conn, "SELECT request_id FROM close_draft")}
    pairs = run_query(conn, QUERY_RECURRENCE, {"window_days": RECURRENCE_WINDOW_DAYS})
    recurring = {r[k] for r in pairs for k in ("first_request_id", "next_request_id")}
    waiting = {r["request_id"] for r in run_query(conn, QUERY_WAITING_PARTS,
                                                  {"as_of": DEMO_AS_OF})}
    holds = {(h["request_id"], h["reason"]) for h in planted["judge_holds"]}
    found = {(r, "recurrence") for r in drafts & recurring}
    found |= {(r, "waiting_part") for r in drafts & waiting}
    assert found == holds
