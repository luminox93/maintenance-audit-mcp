"""상품 정보 검수 도구가 함께 쓰는 읽기. 연결·출력 꼴·입력 검사는 정비 쪽 tools/_common.py를 쓴다."""

from ...tools._common import read_rows
from ..db import resolve_listing_db_path


def read_listing_rows(fetch):
    """상품 정보 검수 자료(환경 변수 LISTING_AUDIT_DB → data/listing.db)를 읽기 전용으로 연다."""
    return read_rows(fetch, resolve_listing_db_path())
