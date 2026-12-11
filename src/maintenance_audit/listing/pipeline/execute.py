"""실행과 사후 검사. 원본은 건드리지 않고 복사본 데이터베이스에서만 승인·반려를 적는다."""

import shutil
from pathlib import Path

from ...constants import DEMO_AS_OF, NOTE_PIPELINE_EXECUTED, VERDICT_APPROVE, VERDICT_REJECT
from ...db import connect_writable, run_sql
from ..db import connect_listing_readonly, resolve_listing_db_path
from ..decision_text import parse_decision_text
from .rules import find_failures

_DRAFT_SQL = "SELECT draft_text FROM decision_draft WHERE request_id = :request_id"
# 결정 → 검수 요청 상태(검수 기록 결과도 같은 낱말)
_STATUS = {VERDICT_APPROVE: "approved", VERDICT_REJECT: "rejected"}


def _apply(conn, request_id, decided_at):
    rows = run_sql(conn, _DRAFT_SQL, {"request_id": request_id})
    parsed = parse_decision_text(rows[0]["draft_text"]) if rows else None
    if parsed is None:
        return False
    status = _STATUS[parsed.verdict]
    cursor = conn.execute(
        "UPDATE listing_request SET status = :status, decided_at = :decided_at, "
        "decision_text = :text WHERE request_id = :request_id AND status = 'pending'",
        {"status": status, "decided_at": decided_at, "text": rows[0]["draft_text"],
         "request_id": request_id})
    if cursor.rowcount != 1:
        return False
    conn.execute(
        "INSERT INTO review_record (request_id, reviewed_at, outcome, reason_code, note) "
        "VALUES (:request_id, :reviewed_at, :outcome, :reason_code, :note)",
        {"request_id": request_id, "reviewed_at": decided_at, "outcome": status,
         "reason_code": parsed.reason_code, "note": NOTE_PIPELINE_EXECUTED})
    return True


def execute(db_path, request_ids, out_path, as_of=DEMO_AS_OF):
    """원본을 out_path로 복사하고 request_ids의 초안 결정을 적는다. 실행한 요청 번호 목록."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(resolve_listing_db_path(db_path), out_path)
    conn = connect_writable(out_path)
    try:
        executed = [rid for rid in request_ids if _apply(conn, rid, f"{as_of}T00:00:00")]
        conn.commit()
    finally:
        conn.close()
    return executed


def post_check(db_path, request_ids, as_of=DEMO_AS_OF):
    """저장된 decision_text를 검사 규칙으로 다시 본다."""
    conn = connect_listing_readonly(db_path)
    try:
        wrong = 0
        for request_id in request_ids:
            rows = run_sql(conn, "SELECT decision_text FROM listing_request "
                                 "WHERE request_id = :request_id", {"request_id": request_id})
            if find_failures(conn, request_id, rows[0]["decision_text"] if rows else None, as_of):
                wrong += 1
        return {"checked": len(request_ids), "wrong_executions": wrong}
    finally:
        conn.close()
