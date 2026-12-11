"""상품 정보 검수 가짜 자료의 수량·재현성·예제 규칙 표시가 약속대로인지."""

from pathlib import Path

from maintenance_audit.constants import LISTING_DEMO_PRODUCT_ID
from maintenance_audit.listing.db import LISTING_SCHEMA_PATH
from maintenance_audit.listing.sample.catalog import RULES_NOTE
from maintenance_audit.listing.sample.output import write_outputs

REPO_FIXTURES = Path(__file__).resolve().parents[2] / "data" / "fixtures" / "listing"
FIXTURE_FILES = ("source.json", "planted.json")
CONTRACT_COUNTS = {
    "category": 5, "vendor": 8, "product": 40, "listing_request": 52, "decision_draft": 14,
    "listing_sheet_row": 52, "review_correction": 2, "supplement_request": 3,
}


def test_counts_match_contract_and_database(listing_conn, listing_planted):
    counts = listing_planted["counts"]
    assert {k: counts[k] for k in CONTRACT_COUNTS} == CONTRACT_COUNTS
    for table, count in counts.items():
        assert listing_conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == count
    statuses = dict(listing_conn.execute(
        "SELECT status, COUNT(*) FROM listing_request GROUP BY status").fetchall())
    assert statuses == {"pending": 16, "approved": 20, "rejected": 16}


def test_generation_is_reproducible_and_committed(listing_generated, tmp_path):
    """같은 seed 값이면 같은 파일. 저장소에 올린 고정 파일도 생성 결과와 같아야 한다."""
    write_outputs(tmp_path, tmp_path / "again.db")
    for name in FIXTURE_FILES:
        fresh = (listing_generated["dir"] / name).read_bytes()
        assert (tmp_path / name).read_bytes() == fresh
        assert (REPO_FIXTURES / name).read_bytes() == fresh


def test_rules_are_marked_as_example(listing_planted):
    assert RULES_NOTE == "예제 규칙이며 실제 규제가 아님"
    assert RULES_NOTE in LISTING_SCHEMA_PATH.read_text(encoding="utf-8").splitlines()[1]
    assert listing_planted["rules_note"] == RULES_NOTE


def test_demo_product_has_corrected_history(listing_conn):
    """결과 요약 질문 l1의 상품은 요청 2건 이상이고, 정정된 반려 기록을 가진다."""
    requests = listing_conn.execute("SELECT COUNT(*) FROM listing_request WHERE product_id = ?",
                                    (LISTING_DEMO_PRODUCT_ID,)).fetchone()[0]
    corrected = listing_conn.execute(
        "SELECT COUNT(*) FROM review_correction AS c "
        "JOIN review_record AS r ON r.record_id = c.record_id "
        "JOIN listing_request AS q ON q.request_id = r.request_id WHERE q.product_id = ?",
        (LISTING_DEMO_PRODUCT_ID,)).fetchone()[0]
    assert requests >= 2 and corrected == 1
