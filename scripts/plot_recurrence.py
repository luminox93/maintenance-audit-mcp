"""증상별 재발 건수 막대 그림(SVG)을 만든다. 바깥 의존성 없음.

사용: python scripts/plot_recurrence.py [데이터베이스 경로]
재발 건수는 질의 03_recurrence 결과(재발 기간 RECURRENCE_WINDOW_DAYS일)에서 센다.
"""

import sys
from collections import Counter
from pathlib import Path

from maintenance_audit.constants import QUERY_RECURRENCE, RECURRENCE_WINDOW_DAYS, SYMPTOMS
from maintenance_audit.db import connect_readonly, run_query
from maintenance_audit.svg_bars import render_bar_svg

OUTPUT_PATH = Path(__file__).resolve().parents[1] / "docs" / "media" / "recurrence.svg"


def count_by_symptom(db_path=None):
    conn = connect_readonly(db_path)
    try:
        rows = run_query(conn, QUERY_RECURRENCE, {"window_days": RECURRENCE_WINDOW_DAYS})
    finally:
        conn.close()
    counts = Counter(row["symptom"] for row in rows)
    return [(symptom, counts.get(symptom, 0)) for symptom in SYMPTOMS]


def render_svg(counts):
    title = f"증상별 재발 건수 (정비 뒤 {RECURRENCE_WINDOW_DAYS}일 안에 같은 장비·같은 증상으로 다시 열린 요청)"
    return render_bar_svg(title, counts)


def main():
    db_path = sys.argv[1] if len(sys.argv) > 1 else None
    OUTPUT_PATH.write_text(render_svg(count_by_symptom(db_path)), encoding="utf-8")
    print(f"저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
