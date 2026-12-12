"""장부 값 바꿔 보기: 시트 행 한 칸을 브라우저 안 사본에서 고치고, 어긋남 찾기 도구를 그 사본에 돌린다.

사본은 원본 데이터베이스를 복사한 파일이다(분야마다 하나). 고칠 수 있는 칸은 도구가 견주는 칸뿐이다.
도구 함수는 환경 변수가 가리키는 파일을 읽으므로, 부르는 동안만 환경 변수를 사본으로 돌려 둔다.
원본 불변 표(정비 기록·검수 기록)를 고치려 하면 스키마의 트리거가 막는다.
"""

import json
import os
import shutil

from demo_runtime import describe_error, paths, to_json
from maintenance_audit.constants import DB_PATH_ENV, LISTING_DB_PATH_ENV
from maintenance_audit.db import connect_readonly, connect_writable, run_sql
from maintenance_audit.listing.tools import listing_sheet_mismatch
from maintenance_audit.tools import find_mismatch

# 분야 → 원본 경로 키, 사본 이름, 환경 변수, 시트 표, 고칠 수 있는 칸, 도구, 불변 표 고치기 SQL
DOMAINS = {
    "maintenance": {
        "source": "db", "copy": "ledger.db", "env": DB_PATH_ENV, "table": "sheet_row",
        "editable": ("equipment_id", "request_id", "status"), "tool": find_mismatch,
        "immutable_sql": "UPDATE maintenance_record SET action = '고친 조치' WHERE record_id = 1",
    },
    "listing": {
        "source": "listing_db", "copy": "listing_ledger.db", "env": LISTING_DB_PATH_ENV,
        "table": "listing_sheet_row", "editable": ("request_id", "product_id", "status"),
        "tool": listing_sheet_mismatch,
        "immutable_sql": "UPDATE review_record SET outcome = 'approved' WHERE record_id = 1",
    },
}


def _copy_path(domain):
    return paths()["build"] / DOMAINS[domain]["copy"]


def _ensure_copy(domain):
    path = _copy_path(domain)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(paths()[DOMAINS[domain]["source"]], path)
    return path


def rows(domain):
    """시트 행 전부(사본이 있으면 사본, 없으면 원본에서 읽음)와 고칠 수 있는 칸 이름."""
    cfg = DOMAINS[domain]
    path = _copy_path(domain)
    conn = connect_readonly(path if path.exists() else paths()[cfg["source"]])
    try:
        found = run_sql(conn, f"SELECT * FROM {cfg['table']} ORDER BY row_no")
    finally:
        conn.close()
    return to_json({"domain": domain, "rows": found, "editable": list(cfg["editable"])})


def _run_tool(domain):
    cfg = DOMAINS[domain]
    path = _ensure_copy(domain)
    before = os.environ.get(cfg["env"])
    os.environ[cfg["env"]] = str(path)
    try:
        return cfg["tool"]()
    finally:
        if before is None:
            os.environ.pop(cfg["env"], None)
        else:
            os.environ[cfg["env"]] = before


def find(domain):
    """어긋남 찾기 도구를 사본(없으면 원본 복사본을 새로 만듦)에 돌린다."""
    return to_json({"domain": domain, "call": DOMAINS[domain]["tool"].__name__ + "()", "result": _run_tool(domain)})


def compare(before_rows, after_rows):
    """고치기 전·뒤 어긋남 목록을 견준다. 행 전체가 같으면 같은 어긋남이다.
    돌려줌: {before_count, new_rows(뒤 목록에서 새로 생기거나 바뀐 행의 차례), gone(앞에만 있던 행)}."""
    return {"before_count": len(before_rows),
            "new_rows": [i for i, row in enumerate(after_rows) if row not in before_rows],
            "gone": [row for row in before_rows if row not in after_rows]}


def save(domain, row_no, values_json):
    """values_json: {칸 이름: 값}. 고칠 수 있는 칸만 사본에 적고, 어긋남 찾기를 다시 돌려 고치기 전과 견준다."""
    cfg = DOMAINS[domain]
    before_rows = _run_tool(domain)["rows"]
    values = {k: (v if v != "" else None) for k, v in json.loads(values_json).items()
              if k in cfg["editable"]}
    conn = connect_writable(_ensure_copy(domain))
    try:
        sets = ", ".join(f"{column} = :{column}" for column in values)
        conn.execute(f"UPDATE {cfg['table']} SET {sets} WHERE row_no = :row_no",
                     {**values, "row_no": int(row_no)})
        conn.commit()
    except Exception as exc:  # NOT NULL 같은 스키마 오류를 화면에 그대로 보인다
        return to_json({"domain": domain, "row_no": int(row_no), "raised": describe_error(exc)})
    finally:
        conn.close()
    found = json.loads(find(domain))
    return to_json({**found, "row_no": int(row_no), "saved": values,
                    "changes": compare(before_rows, found["result"]["rows"])})


def try_immutable(domain):
    """원본 불변 표를 사본에서 고쳐 본다. 트리거가 막으면 그 오류를 그대로 돌려준다."""
    sql = DOMAINS[domain]["immutable_sql"]
    conn = connect_writable(_ensure_copy(domain))
    try:
        conn.execute(sql)
        conn.commit()
        return to_json({"domain": domain, "sql": sql, "raised": None})
    except Exception as exc:
        return to_json({"domain": domain, "sql": sql, "raised": describe_error(exc)})
    finally:
        conn.close()


def reset(domain):
    """사본을 지운다. 원본 데이터베이스는 처음부터 건드리지 않았다."""
    path = _copy_path(domain)
    existed = path.exists()
    if existed:
        path.unlink()
    return to_json({"domain": domain, "removed": existed})
