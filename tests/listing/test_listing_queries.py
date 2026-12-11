"""상품 정보 검수 질의 5개 결과가 정답표(planted.json)와 같은지."""

from maintenance_audit.constants import (DEMO_AS_OF, LISTING_DEMO_PRODUCT_ID,
                                         QUERY_DOCUMENT_STATUS, QUERY_LISTING_SHEET_MISMATCH,
                                         QUERY_PRODUCT_REVIEW_HISTORY, QUERY_REPEAT_REJECTION,
                                         QUERY_SUPPLEMENT_WAITING, REPEAT_REJECT_MIN_COUNT)
from maintenance_audit.db import run_sql
from maintenance_audit.listing.db import run_listing_query

RAW_REPEAT_SQL = """
SELECT p.vendor_id, r.reason_code, COUNT(*) AS n
FROM review_record AS r
JOIN listing_request AS q ON q.request_id = r.request_id
JOIN product AS p ON p.product_id = q.product_id
WHERE r.outcome = 'rejected' GROUP BY p.vendor_id, r.reason_code HAVING COUNT(*) >= :n
"""


def test_sheet_mismatch_matches_planted(listing_conn, listing_planted):
    rows = run_listing_query(listing_conn, QUERY_LISTING_SHEET_MISMATCH)
    found = [{"kind": r["kind"], "row_no": r["row_no"], "request_id": r["request_id"]}
             for r in rows]
    assert sorted(found, key=str) == sorted(listing_planted["mismatches"], key=str)


def test_repeat_rejection_needs_correction(listing_conn, listing_planted):
    """정정을 반영해야만 V-05가 3건이 된다. 보기가 정정을 무시하면 깨진다."""
    rows = run_listing_query(listing_conn, QUERY_REPEAT_REJECTION,
                             {"min_count": REPEAT_REJECT_MIN_COUNT})
    found = [{k: r[k] for k in ("vendor_id", "reason_code", "reject_count")} for r in rows]
    assert found == listing_planted["repeat_rejections"]
    vendor = listing_planted["correction_dependent_vendor"]
    assert vendor in {r["vendor_id"] for r in found}
    raw = run_sql(listing_conn, RAW_REPEAT_SQL, {"n": REPEAT_REJECT_MIN_COUNT})
    assert vendor not in {r["vendor_id"] for r in raw}


def test_expired_documents_match_planted_and_follow_as_of(listing_conn, listing_planted):
    def expired(as_of):
        return [r["document_id"] for r in run_listing_query(
            listing_conn, QUERY_DOCUMENT_STATUS,
            {"product_id": None, "as_of": as_of, "state": "expired"})]
    assert expired(DEMO_AS_OF) == listing_planted["expired_documents"]
    assert expired("2025-01-01") == []


def test_supplement_waiting_matches_planted(listing_conn, listing_planted):
    rows = run_listing_query(listing_conn, QUERY_SUPPLEMENT_WAITING, {"as_of": DEMO_AS_OF})
    assert [r["request_id"] for r in rows] == listing_planted["supplement_waiting"]
    asked = rows[0]["requested_at"][:10]
    assert rows[0]["waiting_days"] > 0
    earlier = run_listing_query(listing_conn, QUERY_SUPPLEMENT_WAITING, {"as_of": "2025-01-01"})
    assert asked > "2025-01-01" and rows[0]["request_id"] not in {r["request_id"] for r in earlier}


def test_product_history_uses_corrected_reason(listing_conn):
    rows = run_listing_query(listing_conn, QUERY_PRODUCT_REVIEW_HISTORY,
                             {"product_id": LISTING_DEMO_PRODUCT_ID})
    rejected = [r for r in rows if r["outcome"] == "rejected"]
    assert [r["reason_code"] for r in rejected] == ["banned_phrase"]
    assert [r["requested_at"] for r in rows] == sorted(r["requested_at"] for r in rows)
