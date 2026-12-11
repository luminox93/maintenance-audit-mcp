"""상품 정보 검수 가짜 자료를 고정 파일(fixtures)과 SQLite 파일로 쓴다."""

from pathlib import Path

from ...db import connect_writable, insert_rows
from ...sample.output import dump_json
from ..db import create_listing_schema
from .dataset import SOURCE_TABLES, build_dataset


def write_database(db_path, source):
    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()
    conn = connect_writable(db_path)
    try:
        create_listing_schema(conn)
        for table in SOURCE_TABLES:
            insert_rows(conn, table, source[table])
        conn.commit()
    finally:
        conn.close()


def write_outputs(fixture_dir, db_path):
    """fixtures 2개(source.json, planted.json)와 데이터베이스를 쓴다."""
    fixture_dir = Path(fixture_dir)
    fixture_dir.mkdir(parents=True, exist_ok=True)
    source, planted = build_dataset()
    dump_json(fixture_dir / "source.json", source)
    dump_json(fixture_dir / "planted.json", planted)
    write_database(db_path, source)
    return planted
