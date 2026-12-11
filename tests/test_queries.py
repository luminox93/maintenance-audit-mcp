"""질의 5개 결과가 정답표(planted.json)와 같은지."""

from maintenance_audit.constants import (DEMO_AS_OF, MOUNTED_LOCATION, QUERY_EQUIPMENT_HISTORY,
                                         QUERY_PART_LOCATION, QUERY_RECURRENCE,
                                         QUERY_SHEET_MISMATCH, QUERY_WAITING_PARTS,
                                         RECURRENCE_WINDOW_DAYS)
from maintenance_audit.db import run_query, run_sql


def test_recurrence_matches_planted(conn, planted):
    rows = run_query(conn, QUERY_RECURRENCE, {"window_days": RECURRENCE_WINDOW_DAYS})
    found = [{"first_request_id": r["first_request_id"], "next_request_id": r["next_request_id"]}
             for r in rows]
    assert sorted(found, key=str) == sorted(planted["recurrences"], key=str)


def test_recurrence_window_is_applied(conn):
    """20일 간격으로 심은 같은 장비·증상 쌍은 30일 창에서만 잡힌다."""
    assert len(run_query(conn, QUERY_RECURRENCE, {"window_days": 30})) == 5


def test_sheet_mismatch_matches_planted(conn, planted):
    rows = run_query(conn, QUERY_SHEET_MISMATCH)
    found = [{"kind": r["kind"], "row_no": r["row_no"], "request_id": r["request_id"]}
             for r in rows]
    assert sorted(found, key=str) == sorted(planted["mismatches"], key=str)


def test_waiting_parts_matches_planted(conn, planted):
    rows = run_query(conn, QUERY_WAITING_PARTS, {"as_of": DEMO_AS_OF})
    assert sorted(r["request_no"] for r in rows) == sorted(planted["waiting_part_requests"])


def test_part_location_is_latest_movement(conn):
    """P-007은 보관함 → 작업대 → 장착 세 번 옮겼다. 첫 이동을 고르면 틀린다."""
    rows = run_query(conn, QUERY_PART_LOCATION, {"part_id": None})
    assert len(rows) == 15
    [row] = run_query(conn, QUERY_PART_LOCATION, {"part_id": "P-007"})
    assert row["location"] == MOUNTED_LOCATION and row["equipment_id"]


def test_equipment_history_uses_corrected_values(conn, planted):
    request_id = planted["correction_dependent_draft"]
    equipment_id, raw_part = run_sql(conn, (
        "SELECT r.equipment_id, m.part_id FROM maintenance_request r "
        "JOIN maintenance_record m USING (request_id) WHERE request_id = :id "
        "AND m.part_id IS NOT NULL"), {"id": request_id})[0].values()
    rows = run_query(conn, QUERY_EQUIPMENT_HISTORY, {"equipment_id": equipment_id})
    parts = [r["part_id"] for r in rows if r["request_id"] == request_id and r["part_id"]]
    assert parts and raw_part not in parts
    keys = [(r["opened_at"], r["performed_at"]) for r in rows]
    assert keys == sorted(keys)
