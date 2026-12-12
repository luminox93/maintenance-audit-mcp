"""SQL 실험대: 저장소의 읽기 전용 연결 또는 쓰기 가능한 연습 복사본에서 SQL 한 문장을 돌린다.

분야(maintenance 정비 기록, listing 상품 정보 검수)마다 데이터베이스와 연습 복사본이 따로 있다.

읽기 전용 연결은 도구가 쓰는 connect_readonly 그대로다(파일 모드 ro + query_only).
연습 복사본은 원본을 복사한 파일에 connect_writable로 붙는다. 불변 트리거는 그대로 살아 있다.
모두 사용자 브라우저 메모리 안 파일이다.
페이지는 브라우저의 주 실행 줄에서 Python을 돌리므로, 두 연결 모두 TIME_LIMIT_SECONDS 시간 한도를 건다.
한도가 없으면 끝없는 재귀 질의 하나가 탭을 얼린다.
"""

import json
import re
import shutil
import time

from demo_runtime import describe_error, paths, to_json
from maintenance_audit.db import connect_readonly, connect_writable, is_time_limit_error, set_time_limit

ROW_LIMIT = 200
TIME_LIMIT_SECONDS = 2.5
# 분야 → (setup이 둔 원본 경로 키, 연습 복사본 파일 이름)
DOMAINS = {"maintenance": ("db", "practice.db"), "listing": ("listing_db", "listing_practice.db")}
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


def source_path(domain):
    return paths()[DOMAINS[domain][0]]


def practice_path(domain):
    return paths()["build"] / DOMAINS[domain][1]


def _practice_connection(domain):
    path = practice_path(domain)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_path(domain), path)
    conn = connect_writable(path)
    set_time_limit(conn, TIME_LIMIT_SECONDS)
    return conn


def _connection(target, domain):
    if target == TARGET_PRACTICE:
        return _practice_connection(domain)
    return connect_readonly(source_path(domain), time_limit=TIME_LIMIT_SECONDS)


def reset_practice(domain):
    path = practice_path(domain)
    existed = path.exists()
    if existed:
        path.unlink()
    return to_json({"removed": existed})


def run_sql(sql, params_json, target, domain):
    """돌려줌: {target, domain, columns, rows(목록의 목록), count, truncated, row_limit, time_limit_s, elapsed_ms}
    또는 {target, domain, raised, time_limited, elapsed_ms}. time_limited는 시간 한도로 멈췄을 때 참이다."""
    started = time.perf_counter()
    reply = {"target": target, "domain": domain, "row_limit": ROW_LIMIT, "time_limit_s": TIME_LIMIT_SECONDS}
    try:
        conn = _connection(target, domain)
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
        reply.update(raised=describe_error(exc), time_limited=is_time_limit_error(exc))
    finally:
        conn.close()
    reply["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 1)
    return to_json(reply)
