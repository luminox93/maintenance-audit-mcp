"""브라우저(Pyodide) 안에서 저장소 코드를 부르는 연결 모듈: 준비 단계.

페이지에 넣은 저장소 파일을 가상 파일 시스템에 풀어 둔 뒤 setup(root)를 부른다.
판정·검사 규칙은 여기서 다시 쓰지 않는다. 저장소의 같은 함수를 그대로 부른다.
JS와 주고받는 값은 모두 JSON 글이다(브라우저 쪽에 Python 객체를 남기지 않는다).
"""

import csv
import json
import os
import sqlite3
import sys
from pathlib import Path

DB_RELATIVE = "data/maintenance.db"
BUILD_RELATIVE = "build"
SOURCE_FIXTURE = "data/fixtures/source.json"
SHEET_FIXTURE = "data/fixtures/maintenance_sheet.csv"
# CSV에서 정수로 읽을 칸. 빈 칸은 NULL로 읽는다(생성기가 None을 빈 칸으로 썼다).
INTEGER_SHEET_COLUMNS = ("row_no",)

_paths = {}


def to_json(value):
    return json.dumps(value, ensure_ascii=False)


def describe_error(exc):
    """예외를 실제 꼴 그대로 보인다: 모듈.클래스 이름과 메시지."""
    kind = type(exc)
    module = "" if kind.__module__ == "builtins" else kind.__module__ + "."
    return {"type": module + kind.__name__, "message": str(exc)}


def sheet_rows(path):
    with open(path, encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return [{key: (int(value) if key in INTEGER_SHEET_COLUMNS else (value if value != "" else None))
             for key, value in row.items()} for row in rows]


def paths():
    if not _paths:
        raise RuntimeError("setup(root)를 먼저 불러야 한다")
    return _paths


def setup(root):
    """저장소 고정 파일로 데이터베이스를 만들고, 도구가 그 파일을 읽게 환경 변수를 둔다."""
    root = Path(root)
    source_dir = str(root / "src")
    if source_dir not in sys.path:
        sys.path.insert(0, source_dir)
    from maintenance_audit.constants import DB_PATH_ENV
    from maintenance_audit.sample.output import write_database

    source = json.loads((root / SOURCE_FIXTURE).read_text(encoding="utf-8"))
    db_path = root / DB_RELATIVE
    db_path.parent.mkdir(parents=True, exist_ok=True)
    write_database(db_path, source, sheet_rows(root / SHEET_FIXTURE))
    os.environ[DB_PATH_ENV] = str(db_path)
    _paths.update(root=root, db=db_path, build=root / BUILD_RELATIVE)
    return to_json({"python": sys.version.split()[0], "sqlite": sqlite3.sqlite_version,
                    "db": DB_RELATIVE})
