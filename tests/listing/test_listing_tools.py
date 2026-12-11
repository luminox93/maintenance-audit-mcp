"""상품 정보 검수 도구 6개: 읽기 전용 연결, 입력 오류 꼴, 질의에 없는 도구 자체 처리(필터·초안 유무)."""

import sqlite3

import pytest

from maintenance_audit.constants import (INVALID_INPUT_ERROR, LISTING_DB_PATH_ENV,
                                         LISTING_MISMATCH_KINDS)
from maintenance_audit.db import run_sql
from maintenance_audit.listing.tools import (listing_document_status, listing_pending_reviews,
                                             listing_product_history, listing_repeat_rejections,
                                             listing_sheet_mismatch, listing_supplement_waiting)
from maintenance_audit.listing.tools._common import read_listing_rows


@pytest.fixture(autouse=True)
def listing_db(listing_generated, monkeypatch):
    monkeypatch.setenv(LISTING_DB_PATH_ENV, str(listing_generated["db"]))
    return listing_generated["db"]


def test_tool_connection_rejects_writes(listing_db):
    """도구가 쓰는 연결이 쓰기 연결로 바뀌면 이 시험이 잡는다."""
    before = listing_db.read_bytes()
    with pytest.raises(sqlite3.OperationalError):
        read_listing_rows(lambda conn: conn.execute(
            "INSERT INTO vendor (vendor_id, joined_on) VALUES ('V-99', '2025-01-01')"))
    assert listing_db.read_bytes() == before


@pytest.mark.parametrize("call", [
    lambda: listing_product_history("S-1"),
    lambda: listing_product_history("S-0001'; DROP TABLE product; --"),
    lambda: listing_document_status(product_id="D-0001"),
    lambda: listing_document_status(as_of="2025-02-30"),
    lambda: listing_document_status(state="old"),
    lambda: listing_pending_reviews("V-5"),
    lambda: listing_repeat_rejections(0),
    lambda: listing_repeat_rejections(11),
    lambda: listing_repeat_rejections(True),
    lambda: listing_sheet_mismatch("unknown_kind"),
    lambda: listing_supplement_waiting("2025/03/31"),
])
def test_invalid_input_returns_error_shape(call):
    result = call()
    assert set(result) == {"error", "detail"}
    assert result["error"] == INVALID_INPUT_ERROR and result["detail"]


@pytest.mark.parametrize("kind", LISTING_MISMATCH_KINDS)
def test_sheet_mismatch_filters_one_kind(kind, listing_planted):
    result = listing_sheet_mismatch(kind)
    expected = [m for m in listing_planted["mismatches"] if m["kind"] == kind]
    assert result["count"] == len(expected) == len(result["rows"])
    assert {r["kind"] for r in result["rows"]} == {kind}


def test_pending_reviews_marks_drafts(listing_conn):
    """has_draft는 판정 문구 초안이 있는 대기 요청에만 참이다."""
    result = listing_pending_reviews()
    assert result["count"] == len(run_sql(listing_conn, "SELECT 1 FROM v_pending_request"))
    drafted = {r["request_id"] for r in run_sql(listing_conn,
                                                 "SELECT request_id FROM decision_draft")}
    assert {r["request_id"] for r in result["rows"] if r["has_draft"]} == drafted
    assert all(isinstance(r["has_draft"], bool) for r in result["rows"])


def test_pending_reviews_filters_vendor():
    rows = listing_pending_reviews()["rows"]
    vendor_id = rows[0]["vendor_id"]
    narrowed = listing_pending_reviews(vendor_id)
    assert narrowed["count"] == sum(r["vendor_id"] == vendor_id for r in rows)
    assert {r["vendor_id"] for r in narrowed["rows"]} == {vendor_id}
