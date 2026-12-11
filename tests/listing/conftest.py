"""상품 정보 검수 시험 공통 준비. 자료는 tests/conftest.py의 listing_generated가 임시 폴더에 만든다."""

import pytest

from maintenance_audit.db import connect_writable
from maintenance_audit.listing.db import connect_listing_readonly


@pytest.fixture(scope="session")
def listing_planted(listing_generated):
    return listing_generated["planted"]


@pytest.fixture
def listing_conn(listing_generated):
    connection = connect_listing_readonly(listing_generated["db"])
    yield connection
    connection.close()


@pytest.fixture
def listing_scratch_conn(listing_generated, tmp_path):
    """쓰기 시험용 복사본 연결."""
    copy = tmp_path / "listing_copy.db"
    copy.write_bytes(listing_generated["db"].read_bytes())
    connection = connect_writable(copy)
    yield connection
    connection.close()
