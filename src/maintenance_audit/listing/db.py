"""상품 정보 검수 자료의 경로·연결·질의. 정비 쪽 db.py 함수를 그대로 쓴다."""

import os

from ..constants import LISTING_DB_PATH_ENV, LISTING_DEFAULT_DB_PATH, LISTING_SQL_DIR
from ..db import REPO_ROOT, connect_readonly, create_schema, resolve_db_path, run_query

LISTING_SQL_PATH = REPO_ROOT / LISTING_SQL_DIR
LISTING_SCHEMA_PATH = LISTING_SQL_PATH / "schema.sql"
LISTING_QUERY_DIR = LISTING_SQL_PATH / "queries"


def resolve_listing_db_path(path=None):
    """인자 → 환경 변수 LISTING_AUDIT_DB → 기본 경로 data/listing.db 차례."""
    return resolve_db_path(path or os.environ.get(LISTING_DB_PATH_ENV) or LISTING_DEFAULT_DB_PATH)


def connect_listing_readonly(path=None):
    return connect_readonly(resolve_listing_db_path(path))


def create_listing_schema(conn):
    create_schema(conn, LISTING_SCHEMA_PATH)


def run_listing_query(conn, name, params=None):
    """sql/listing/queries/<name>.sql을 돌린다."""
    return run_query(conn, name, params, LISTING_QUERY_DIR)
