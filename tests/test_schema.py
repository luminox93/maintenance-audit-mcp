"""불변 트리거와 읽기 전용 연결."""

import sqlite3
import time

import pytest

IMMUTABLE = {
    "maintenance_record": ("record_id", "action = 'x'"),
    "correction": ("correction_id", "reason = 'x'"),
    "part_movement": ("movement_id", "to_location = 'x'"),
}


@pytest.mark.parametrize("table", IMMUTABLE)
@pytest.mark.parametrize("operation", ["update", "delete"])
def test_immutable_tables_reject_changes(scratch_conn, table, operation):
    key, assignment = IMMUTABLE[table]
    sql = (f"UPDATE {table} SET {assignment} WHERE {key} = 1" if operation == "update"
           else f"DELETE FROM {table} WHERE {key} = 1")
    with pytest.raises(sqlite3.IntegrityError, match=f"immutable: {table}"):
        scratch_conn.execute(sql)


def test_request_identity_fixed_but_status_editable(scratch_conn):
    """닫기 실행 단계가 상태·닫는 문구를 쓸 수 있어야 하고, 장비·증상은 못 바꿔야 한다."""
    request_id = scratch_conn.execute(
        "SELECT request_id FROM maintenance_request WHERE status = 'open' LIMIT 1").fetchone()[0]
    scratch_conn.execute(
        "UPDATE maintenance_request SET status = 'closed', closed_at = '2025-03-31T00:00:00', "
        "close_text = 'x' WHERE request_id = ?", (request_id,))
    with pytest.raises(sqlite3.IntegrityError, match="immutable: maintenance_request"):
        scratch_conn.execute("UPDATE maintenance_request SET symptom = 'x' "
                             "WHERE request_id = ?", (request_id,))


def test_readonly_connection_rejects_writes(conn):
    with pytest.raises(sqlite3.OperationalError):
        conn.execute("UPDATE close_draft SET draft_text = 'x'")


def test_readonly_connection_rejects_attach_and_query_only_change(conn, tmp_path):
    # ATTACH로 붙인 새 파일에 쓰는 길: 붙이기와 query_only 끄기가 모두 거절되고 파일이 생기지 않는다
    other = tmp_path / "other.db"
    with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
        conn.execute(f"ATTACH '{other}' AS y")
    with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
        conn.execute("PRAGMA query_only = 0")
    assert conn.execute("PRAGMA query_only").fetchone()[0] == 1
    assert not other.exists()


def test_readonly_time_limit_stops_endless_query(generated):
    # 끝없는 재귀 질의는 한도 없이 돌리면 영영 끝나지 않는다. 한도를 주면 그 안에 멈춘다.
    from maintenance_audit.db import connect_readonly, is_time_limit_error

    endless = "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c) SELECT count(*) FROM c"
    limited = connect_readonly(generated["db"], time_limit=0.3)
    started = time.monotonic()
    with pytest.raises(sqlite3.OperationalError) as caught:
        limited.execute(endless).fetchone()
    assert is_time_limit_error(caught.value)
    assert time.monotonic() - started < 3
    limited.close()
