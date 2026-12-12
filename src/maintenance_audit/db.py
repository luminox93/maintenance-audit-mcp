"""SQLite 연결과 이름 붙은 질의 실행. 도구·파이프라인·생성기가 함께 쓴다."""

import os
import sqlite3
import time
from pathlib import Path

from .constants import DB_PATH_ENV, DEFAULT_DB_PATH

REPO_ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = REPO_ROOT / "sql"
SCHEMA_PATH = SQL_DIR / "schema.sql"
QUERY_DIR = SQL_DIR / "queries"
# 읽기 전용 연결에서 값을 바꾸지 못하게 하는 PRAGMA(읽기는 허용).
LOCKED_PRAGMAS = frozenset({"query_only"})
# 시간 한도를 볼 간격(SQLite 가상 기계 명령 수). 작을수록 빨리 멈추고 조금 느려진다.
PROGRESS_STEPS = 10_000


def resolve_db_path(path=None):
    """인자 → 환경 변수 → 기본 경로 차례로 데이터베이스 경로를 고른다."""
    chosen = path or os.environ.get(DB_PATH_ENV) or DEFAULT_DB_PATH
    candidate = Path(chosen)
    return candidate if candidate.is_absolute() else REPO_ROOT / candidate


def _readonly_authorizer(action, arg1, arg2, _db_name, _trigger):
    """ATTACH(다른 파일 붙이기)와 query_only 바꾸기를 거절한다. 나머지는 허용한다."""
    if action == sqlite3.SQLITE_ATTACH:
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_PRAGMA and (arg1 or "").lower() in LOCKED_PRAGMAS and arg2 is not None:
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def set_time_limit(conn, seconds):
    """지금부터 seconds초가 지나면 돌던 문장을 멈춘다(sqlite3.OperationalError 'interrupted').

    끝없는 재귀 질의도 멈춘다. 다시 부르면 그때부터 새로 센다. None이면 한도를 푼다.
    """
    if seconds is None:
        conn.set_progress_handler(None, 0)
        return
    deadline = time.monotonic() + seconds
    conn.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, PROGRESS_STEPS)


def is_time_limit_error(exc):
    """set_time_limit이 멈춘 문장의 예외인가."""
    return isinstance(exc, sqlite3.OperationalError) and str(exc) == "interrupted"


def connect_readonly(path=None, time_limit=None):
    """읽기 전용 연결. 파일 열기 모드와 query_only 두 겹으로 쓰기를 막는다.
    ATTACH와 query_only 바꾸기는 권한 검사로 거절한다(붙인 다른 파일에 쓰는 길을 막는다).
    time_limit(초)을 주면 연결을 연 때부터 그 시간이 지나면 돌던 문장을 멈춘다(set_time_limit)."""
    db_path = resolve_db_path(path)
    if not db_path.exists():
        raise FileNotFoundError(f"데이터베이스 파일이 없다: {db_path}")
    conn = sqlite3.connect(f"{db_path.as_uri()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    conn.set_authorizer(_readonly_authorizer)
    if time_limit is not None:
        set_time_limit(conn, time_limit)
    return conn


def connect_writable(path):
    """생성기·실행 단계 전용 쓰기 연결. 외래 키 검사를 켠다."""
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_schema(conn, schema_path=SCHEMA_PATH):
    conn.executescript(Path(schema_path).read_text(encoding="utf-8"))


def load_query(name, query_dir=QUERY_DIR):
    return (Path(query_dir) / f"{name}.sql").read_text(encoding="utf-8")


def run_query(conn, name, params=None, query_dir=QUERY_DIR):
    """<query_dir>/<name>.sql을 이름 붙은 매개변수로 돌려 dict 목록을 돌려준다."""
    cursor = conn.execute(load_query(name, query_dir), params or {})
    return [dict(row) for row in cursor.fetchall()]


def run_sql(conn, sql, params=None):
    cursor = conn.execute(sql, params or {})
    return [dict(row) for row in cursor.fetchall()]


def insert_rows(conn, table, rows):
    """dict 행 목록을 표에 넣는다. 칸 이름은 첫 행의 키 차례를 따른다."""
    if not rows:
        return
    columns = list(rows[0])
    sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join('?' * len(columns))})"
    conn.executemany(sql, [tuple(row[c] for c in columns) for row in rows])
