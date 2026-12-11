"""파이프라인 실행: 판정 → 검사 → 실행 → 사후 검사를 브라우저 안 복사본에서 돌린다.

run_pipeline을 그대로 부른다(두 번째 판정기는 끔). 건별 표를 위해
두 복사본(검사 뒤 실행, 검사 없이 실행)에 저장된 값을 같은 검사 함수로 다시 읽는다.
"""

import time

from demo_runtime import paths, to_json
from maintenance_audit.constants import (DEMO_AS_OF, PIPELINE_DB_NAME,
                                         PIPELINE_WITHOUT_CHECK_DB_NAME, VERDICT_CLOSE)
from maintenance_audit.db import connect_readonly, run_sql
from maintenance_audit.pipeline.close_text import find_failures
from maintenance_audit.pipeline.run import run_pipeline

_STORED_SQL = ("SELECT status, close_text FROM maintenance_request "
               "WHERE request_id = :request_id")


def _stored(db_path, request_ids):
    """복사본에 저장된 상태와 저장된 문구의 틀림 코드."""
    conn = connect_readonly(db_path)
    try:
        stored = {}
        for request_id in request_ids:
            row = run_sql(conn, _STORED_SQL, {"request_id": request_id})[0]
            failures = find_failures(conn, request_id, row["close_text"]) \
                if row["status"] == "closed" else None
            stored[request_id] = {"status": row["status"], "failures": failures}
        return stored
    finally:
        conn.close()


def run():
    started = time.perf_counter()
    build = paths()["build"]
    summary, detail = run_pipeline(paths()["db"], DEMO_AS_OF, build, opinion=False)
    ids = [d["request_id"] for d in detail["decisions"]]
    checks = {c["request_id"]: c for c in detail["checks"]}
    checked_copy = _stored(build / PIPELINE_DB_NAME, ids)
    unchecked_copy = _stored(build / PIPELINE_WITHOUT_CHECK_DB_NAME, ids)
    rows = []
    for decision in detail["decisions"]:
        request_id = decision["request_id"]
        check = checks.get(request_id)
        rows.append({
            "request_id": request_id, "verdict": decision["verdict"],
            "reasons": decision["reasons"],
            "check_passed": None if check is None else check["passed"],
            "check_failures": None if check is None else check["failures"],
            "executed": request_id in detail["executed"],
            "stored_status": checked_copy[request_id]["status"],
            "without_check_executed": decision["verdict"] == VERDICT_CLOSE,
            "without_check_failures": unchecked_copy[request_id]["failures"],
        })
    return to_json({"summary": summary, "rows": rows, "as_of": DEMO_AS_OF,
                    "elapsed_ms": round((time.perf_counter() - started) * 1000, 1)})


def reset():
    """두 복사본을 지워 처음 상태로 돌린다. 원본 데이터베이스는 건드리지 않았다."""
    removed = []
    for name in (PIPELINE_DB_NAME, PIPELINE_WITHOUT_CHECK_DB_NAME):
        path = paths()["build"] / name
        if path.exists():
            path.unlink()
            removed.append(name)
    return to_json({"removed": removed})
