"""SQLite 연결과 이름 붙은 질의 실행. 도구·파이프라인·생성기가 함께 쓴다."""

import os
import sqlite3
from pathlib import Path

from .constants import DB_PATH_ENV, DEFAULT_DB_PATH

REPO_ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = REPO_ROOT / "sql"
SCHEMA_PATH = SQL_DIR / "schema.sql"
QUERY_DIR = SQL_DIR / "queries"


def resolve_db_path(path=None):
    """인자 → 환경 변수 → 기본 경로 차례로 데이터베이스 경로를 고른다."""
    chosen = path or os.environ.get(DB_PATH_ENV) or DEFAULT_DB_PATH
    candidate = Path(chosen)
    return candidate if candidate.is_absolute() else REPO_ROOT / candidate


def connect_readonly(path=None):
    """읽기 전용 연결. 파일 열기 모드와 query_only 두 겹으로 쓰기를 막는다."""
    db_path = resolve_db_path(path)
    if not db_path.exists():
        raise FileNotFoundError(f"데이터베이스 파일이 없다: {db_path}")
    conn = sqlite3.connect(f"{db_path.as_uri()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    return conn


def connect_writable(path):
    """생성기·실행 단계 전용 쓰기 연결. 외래 키 검사를 켠다."""
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_schema(conn):
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


def load_query(name):
    return (QUERY_DIR / f"{name}.sql").read_text(encoding="utf-8")


def run_query(conn, name, params=None):
    """sql/queries/<name>.sql을 이름 붙은 매개변수로 돌려 dict 목록을 돌려준다."""
    cursor = conn.execute(load_query(name), params or {})
    return [dict(row) for row in cursor.fetchall()]


def run_sql(conn, sql, params=None):
    cursor = conn.execute(sql, params or {})
    return [dict(row) for row in cursor.fetchall()]
