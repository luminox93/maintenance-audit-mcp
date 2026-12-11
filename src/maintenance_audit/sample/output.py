"""가짜 자료를 고정 파일(fixtures)과 SQLite 파일로 쓴다."""

import csv
import json
from pathlib import Path

from ..db import connect_writable, create_schema
from .dataset import SHEET_COLUMNS, SOURCE_TABLES, build_dataset


def _dump_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_sheet_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=SHEET_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _insert(conn, table, rows):
    if not rows:
        return
    columns = list(rows[0])
    sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join('?' * len(columns))})"
    conn.executemany(sql, [tuple(row[c] for c in columns) for row in rows])


def write_database(db_path, source, sheet):
    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()
    conn = connect_writable(db_path)
    try:
        create_schema(conn)
        for table in SOURCE_TABLES:
            _insert(conn, table, source[table])
        _insert(conn, "sheet_row", [{c: row[c] for c in SHEET_COLUMNS} for row in sheet])
        conn.commit()
    finally:
        conn.close()


def write_outputs(fixture_dir, db_path):
    """fixtures 3개(source.json, maintenance_sheet.csv, planted.json)와 데이터베이스를 쓴다."""
    fixture_dir = Path(fixture_dir)
    fixture_dir.mkdir(parents=True, exist_ok=True)
    source, sheet, planted = build_dataset()
    sheet = [{c: row[c] for c in SHEET_COLUMNS} for row in sheet]
    _dump_json(fixture_dir / "source.json", source)
    _write_sheet_csv(fixture_dir / "maintenance_sheet.csv", sheet)
    _dump_json(fixture_dir / "planted.json", planted)
    write_database(db_path, source, sheet)
    return planted
