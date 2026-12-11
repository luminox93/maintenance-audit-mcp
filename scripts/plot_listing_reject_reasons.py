"""상품 정보 검수: 반려 사유별 반려 건수 막대 그림(SVG)을 만든다. 바깥 의존성 없음.

사용: python scripts/plot_listing_reject_reasons.py [상품 정보 검수 데이터베이스 경로]
건수는 질의 03_repeat_rejection(min_count=1, 정정 반영) 결과를 사유별로 더한 값이다.
제목에는 같은 공급사·같은 사유가 REPEAT_REJECT_MIN_COUNT건 이상인 묶음을 적는다.
"""

import sys
from collections import Counter
from pathlib import Path

from maintenance_audit.constants import (QUERY_REPEAT_REJECTION, REJECT_REASONS,
                                         REPEAT_REJECT_MIN_COUNT)
from maintenance_audit.listing.db import connect_listing_readonly, run_listing_query
from maintenance_audit.svg_bars import BarLayout, render_bar_svg

OUTPUT_PATH = Path(__file__).resolve().parents[1] / "docs" / "media" / "listing_reject_reasons.svg"
LAYOUT = BarLayout(width=760, left=150, bar_unit=60, bar_color="#8a5a2b")


def reject_rows(db_path=None):
    conn = connect_listing_readonly(db_path)
    try:
        return run_listing_query(conn, QUERY_REPEAT_REJECTION, {"min_count": 1})
    finally:
        conn.close()


def count_by_reason(rows):
    counts = Counter()
    for row in rows:
        counts[row["reason_code"]] += row["reject_count"]
    return [(label, counts.get(code, 0)) for code, label in REJECT_REASONS.items()]


def repeat_note(rows):
    repeats = [f"{r['vendor_id']} {REJECT_REASONS[r['reason_code']]} {r['reject_count']}건"
               for r in rows if r["reject_count"] >= REPEAT_REJECT_MIN_COUNT]
    return ", ".join(repeats) or "없음"


def render_svg(rows):
    title = (f"반려 사유별 반려 건수 (정정 반영) · 같은 공급사·같은 사유 "
             f"{REPEAT_REJECT_MIN_COUNT}건 이상: {repeat_note(rows)}")
    return render_bar_svg(title, count_by_reason(rows), LAYOUT)


def main():
    db_path = sys.argv[1] if len(sys.argv) > 1 else None
    OUTPUT_PATH.write_text(render_svg(reject_rows(db_path)), encoding="utf-8")
    print(f"저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
