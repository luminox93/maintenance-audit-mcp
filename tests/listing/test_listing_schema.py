"""상품 정보 검수 스키마: 불변 트리거와 검수 요청 고정 칸."""

import sqlite3

import pytest

IMMUTABLE = {
    "review_record": ("record_id", "note = 'x'"),
    "review_correction": ("correction_id", "reason = 'x'"),
}


@pytest.mark.parametrize("table", IMMUTABLE)
@pytest.mark.parametrize("operation", ["update", "delete"])
def test_immutable_tables_reject_changes(listing_scratch_conn, table, operation):
    key, assignment = IMMUTABLE[table]
    sql = (f"UPDATE {table} SET {assignment} WHERE {key} = 1" if operation == "update"
           else f"DELETE FROM {table} WHERE {key} = 1")
    with pytest.raises(sqlite3.IntegrityError, match=f"immutable: {table}"):
        listing_scratch_conn.execute(sql)


def test_request_identity_fixed_but_status_editable(listing_scratch_conn):
    """실행 단계가 상태·결정 문구를 쓸 수 있어야 하고, 상품 번호는 못 바꿔야 한다."""
    request_id = listing_scratch_conn.execute(
        "SELECT request_id FROM listing_request WHERE status = 'pending' LIMIT 1").fetchone()[0]
    listing_scratch_conn.execute(
        "UPDATE listing_request SET status = 'approved', decided_at = '2025-03-31T00:00:00', "
        "decision_text = 'x' WHERE request_id = ?", (request_id,))
    with pytest.raises(sqlite3.IntegrityError, match="immutable: listing_request"):
        listing_scratch_conn.execute("UPDATE listing_request SET product_id = 'S-0001' "
                                     "WHERE request_id = ?", (request_id,))


def test_readonly_connection_rejects_writes(listing_conn):
    with pytest.raises(sqlite3.OperationalError):
        listing_conn.execute("UPDATE decision_draft SET draft_text = 'x'")
