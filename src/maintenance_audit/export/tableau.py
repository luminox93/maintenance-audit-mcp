"""Tableau Public에 올릴 CSV 쓰기. 표는 tables.build_tables가 만든 긴 꼴을 그대로 쓴다."""

import csv
from pathlib import Path

from .constants import TABLEAU_CLOSE_TEXT, TABLEAU_MISMATCH, TABLEAU_PIPELINE, TABLEAU_RECURRENCE

FILE_NAMES = {
    "recurrence": TABLEAU_RECURRENCE,
    "mismatch": TABLEAU_MISMATCH,
    "pipeline": TABLEAU_PIPELINE,
    "close_text": TABLEAU_CLOSE_TEXT,
}


def write_csv(path, table):
    """UTF-8(BOM 붙임: 엑셀로 열어도 한글이 깨지지 않게), 빈 값은 빈 칸."""
    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(table.columns)
        writer.writerows([["" if v is None else v for v in row] for row in table.rows])


def write_tableau_files(tables, out_dir):
    """표 네 개를 out_dir 아래 CSV 네 개로 쓰고 {파일 경로: 행 수}를 돌려준다."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written = {}
    for key, name in FILE_NAMES.items():
        path = out / name
        write_csv(path, tables[key])
        written[path] = len(tables[key].rows)
    return written
