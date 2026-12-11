"""SQL 실험대: 저장소의 읽기 전용 연결 또는 쓰기 가능한 연습 복사본에서 SQL 한 문장을 돌린다.

읽기 전용 연결은 도구가 쓰는 connect_readonly 그대로다(파일 모드 ro + query_only).
연습 복사본은 원본을 복사한 파일에 connect_writable로 붙는다. 불변 트리거는 그대로 살아 있다.
모두 사용자 브라우저 메모리 안 파일이다.
"""

import json
import re
import shutil
import time

from demo_runtime import describe_error, paths, to_json
from maintenance_audit.db import connect_readonly, connect_writable

ROW_LIMIT = 200
PRACTICE_DB_NAME = "practice.db"
TARGET_READONLY = "readonly"
TARGET_PRACTICE = "practice"
_INTEGER_TEXT = re.compile(r"-?\d+")


def _params(params_json):
    """빈 칸은 NULL, 숫자 글은 정수, 그 밖은 글 그대로."""
    params = {}
    for key, value in json.loads(params_json).items():
        if value == "":
            params[key] = None
        elif isinstance(value, str) and _INTEGER_TEXT.fullmatch(value.strip()):
            params[key] = int(value.strip())
        else:
            params[key] = value
    return params


def practice_path():
    return paths()["build"] / PRACTICE_DB_NAME


def _practice_connection():
    path = practice_path()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(paths()["db"], path)
    return connect_writable(path)


def reset_practice():
    path = practice_path()
    existed = path.exists()
    if existed:
        path.unlink()
    return to_json({"removed": existed})


def run_sql(sql, params_json, target):
    """돌려줌: {target, columns, rows(목록의 목록), count, truncated, row_limit, elapsed_ms}
    또는 {target, raised, elapsed_ms}."""
    started = time.perf_counter()
    reply = {"target": target, "row_limit": ROW_LIMIT}
    try:
        conn = _practice_connection() if target == TARGET_PRACTICE else connect_readonly()
    except Exception as exc:
        reply.update(raised=describe_error(exc), elapsed_ms=0.0)
        return to_json(reply)
    try:
        cursor = conn.execute(sql, _params(params_json))
        columns = [item[0] for item in cursor.description or ()]
        fetched = cursor.fetchmany(ROW_LIMIT + 1) if columns else []
        if target == TARGET_PRACTICE:
            conn.commit()
        rows = [list(row) for row in fetched[:ROW_LIMIT]]
        reply.update(columns=columns, rows=rows, count=len(rows),
                     truncated=len(fetched) > ROW_LIMIT, changes=conn.total_changes)
    except Exception as exc:  # sqlite3 오류를 화면에 그대로 보인다
        reply.update(raised=describe_error(exc))
    finally:
        conn.close()
    reply["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 1)
    return to_json(reply)
