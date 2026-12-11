"""증상별 재발 건수 막대 그림(SVG)을 만든다. 바깥 의존성 없음.

사용: python scripts/plot_recurrence.py [데이터베이스 경로]
재발 건수는 질의 03_recurrence 결과(재발 기간 RECURRENCE_WINDOW_DAYS일)에서 센다.
"""

import sys
from collections import Counter
from pathlib import Path

from maintenance_audit.constants import QUERY_RECURRENCE, RECURRENCE_WINDOW_DAYS, SYMPTOMS
from maintenance_audit.db import connect_readonly, run_query

OUTPUT_PATH = Path(__file__).resolve().parents[1] / "docs" / "media" / "recurrence.svg"
WIDTH, ROW_HEIGHT, LEFT, RIGHT, TOP = 560, 34, 110, 40, 56
BAR_UNIT = 120
BAR_COLOR, TEXT_COLOR, GRID_COLOR = "#2f6f9f", "#222222", "#dddddd"


def count_by_symptom(db_path=None):
    conn = connect_readonly(db_path)
    try:
        rows = run_query(conn, QUERY_RECURRENCE, {"window_days": RECURRENCE_WINDOW_DAYS})
    finally:
        conn.close()
    counts = Counter(row["symptom"] for row in rows)
    return [(symptom, counts.get(symptom, 0)) for symptom in SYMPTOMS]


def render_svg(counts):
    height = TOP + ROW_HEIGHT * len(counts) + 24
    title = f"증상별 재발 건수 (정비 뒤 {RECURRENCE_WINDOW_DAYS}일 안에 같은 장비·같은 증상으로 다시 열린 요청)"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" font-family="sans-serif" font-size="13">',
        f'<title>{title}</title>',
        f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>',
        f'<text x="12" y="24" fill="{TEXT_COLOR}" font-size="14" font-weight="bold">{title}</text>',
    ]
    for index, (symptom, count) in enumerate(counts):
        y = TOP + index * ROW_HEIGHT
        parts.append(f'<line x1="{LEFT}" y1="{y + ROW_HEIGHT}" x2="{WIDTH - RIGHT}" '
                     f'y2="{y + ROW_HEIGHT}" stroke="{GRID_COLOR}"/>')
        parts.append(f'<text x="{LEFT - 8}" y="{y + 21}" text-anchor="end" '
                     f'fill="{TEXT_COLOR}">{symptom}</text>')
        parts.append(f'<rect x="{LEFT}" y="{y + 6}" width="{count * BAR_UNIT}" height="22" '
                     f'fill="{BAR_COLOR}"/>')
        parts.append(f'<text x="{LEFT + count * BAR_UNIT + 8}" y="{y + 22}" '
                     f'fill="{TEXT_COLOR}">{count}건</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main():
    db_path = sys.argv[1] if len(sys.argv) > 1 else None
    OUTPUT_PATH.write_text(render_svg(count_by_symptom(db_path)), encoding="utf-8")
    print(f"저장: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
