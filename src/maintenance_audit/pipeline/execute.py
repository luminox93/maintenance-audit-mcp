"""실행과 사후 검사. 원본은 건드리지 않고 복사본 데이터베이스에서만 닫는다."""

import shutil
from pathlib import Path

from ..constants import DEMO_AS_OF
from ..db import connect_readonly, connect_writable, resolve_db_path, run_sql
from .close_text import find_failures


def execute(db_path, request_ids, out_path, as_of=DEMO_AS_OF):
    """원본을 out_path로 복사하고 request_ids를 닫는다. 실행한 요청 번호 목록을 돌려준다."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(resolve_db_path(db_path), out_path)
    conn = connect_writable(out_path)
    executed = []
    try:
        for request_id in request_ids:
            cursor = conn.execute(
                "UPDATE maintenance_request SET status = 'closed', closed_at = :closed_at, "
                "close_text = (SELECT draft_text FROM close_draft WHERE request_id = :request_id) "
                "WHERE request_id = :request_id AND status = 'open'",
                {"request_id": request_id, "closed_at": f"{as_of}T00:00:00"})
            if cursor.rowcount == 1:
                executed.append(request_id)
        conn.commit()
    finally:
        conn.close()
    return executed


def post_check(db_path, request_ids):
    """저장된 close_text를 검사 규칙으로 다시 본다."""
    conn = connect_readonly(db_path)
    try:
        wrong = 0
        for request_id in request_ids:
            rows = run_sql(conn, "SELECT close_text FROM maintenance_request "
                                 "WHERE request_id = :request_id", {"request_id": request_id})
            text = rows[0]["close_text"] if rows else None
            if find_failures(conn, request_id, text):
                wrong += 1
        return {"checked": len(request_ids), "wrong_executions": wrong}
    finally:
        conn.close()
