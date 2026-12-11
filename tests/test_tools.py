"""도구 6개: 읽기 전용 연결, 입력 오류 꼴, 질의에 없는 도구 자체 처리(필터·초안 유무)."""

import sqlite3

import pytest

from maintenance_audit.constants import DB_PATH_ENV, INVALID_INPUT_ERROR, MISMATCH_KINDS
from maintenance_audit.db import run_sql
from maintenance_audit.tools import (find_mismatch, open_issues, part_location, recurrence_check,
                                     robot_history, waiting_parts)
from maintenance_audit.tools._common import read_rows


@pytest.fixture(autouse=True)
def generated_db(generated, monkeypatch):
    monkeypatch.setenv(DB_PATH_ENV, str(generated["db"]))
    return generated["db"]


def test_tool_connection_rejects_writes(generated_db):
    """도구가 쓰는 연결이 쓰기 연결로 바뀌면 이 시험이 잡는다."""
    before = generated_db.read_bytes()
    with pytest.raises(sqlite3.OperationalError):
        read_rows(lambda conn: conn.execute(
            "INSERT INTO equipment (equipment_id, in_service_date) VALUES ('R-999', '2025-01-01')"))
    assert generated_db.read_bytes() == before


@pytest.mark.parametrize("call", [
    lambda: robot_history("R-3"),
    lambda: robot_history("R-003; DROP TABLE equipment"),
    lambda: part_location("7"),
    lambda: open_issues("T-0001"),
    lambda: recurrence_check(0),
    lambda: recurrence_check(61),
    lambda: recurrence_check(True),
    lambda: find_mismatch("unknown_kind"),
    lambda: waiting_parts("2025-02-30"),
    lambda: waiting_parts("2025/03/31"),
])
def test_invalid_input_returns_error_shape(call):
    result = call()
    assert set(result) == {"error", "detail"}
    assert result["error"] == INVALID_INPUT_ERROR and result["detail"]


@pytest.mark.parametrize("kind", MISMATCH_KINDS)
def test_find_mismatch_filters_one_kind(kind, planted):
    result = find_mismatch(kind)
    expected = [m for m in planted["mismatches"] if m["kind"] == kind]
    assert result["count"] == len(expected) == len(result["rows"])
    assert {r["kind"] for r in result["rows"]} == {kind}


def test_open_issues_marks_drafts(conn):
    """has_draft는 닫는 문구 초안이 있는 열린 요청에만 참이다."""
    result = open_issues()
    assert result["count"] == len(run_sql(conn, "SELECT 1 FROM v_open_request"))
    drafted = {r["request_id"] for r in run_sql(conn, "SELECT request_id FROM close_draft")}
    assert {r["request_id"] for r in result["rows"] if r["has_draft"]} == drafted
    assert all(isinstance(r["has_draft"], bool) for r in result["rows"])


def test_open_issues_filters_equipment():
    rows = open_issues()["rows"]
    equipment_id = rows[0]["equipment_id"]
    narrowed = open_issues(equipment_id)
    assert narrowed["count"] == sum(r["equipment_id"] == equipment_id for r in rows)
    assert {r["equipment_id"] for r in narrowed["rows"]} == {equipment_id}
