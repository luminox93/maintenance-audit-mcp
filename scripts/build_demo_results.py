"""결과 요약 data/fixtures/demo_results.json을 만든다.

사용: python scripts/build_demo_results.py [데이터베이스 경로]
질문 6개는 MCP 도구 함수를 그대로 불러 답을 얻고, 파이프라인 요약을 붙인다.
상품 정보 검수 결과 요약 data/fixtures/listing/demo_results.json도 함께 만든다
(상품 정보 검수 자료는 LISTING_AUDIT_DB 환경 변수 또는 data/listing.db).
docs/index.html에 넣는 일은 이 스크립트가 하지 않는다.
"""

import json
import os
import sys
from pathlib import Path

from maintenance_audit.constants import DB_PATH_ENV, DEMO_AS_OF, RECURRENCE_WINDOW_DAYS, SEED
from maintenance_audit.db import connect_readonly, resolve_db_path, run_sql
from maintenance_audit.listing.results import build_listing_results
from maintenance_audit.pipeline.run import run_pipeline
from maintenance_audit.tools import (
    find_mismatch,
    open_issues,
    part_location,
    recurrence_check,
    robot_history,
    waiting_parts,
)

FIXTURE_DIR = Path(__file__).resolve().parents[1] / "data" / "fixtures"
OUTPUT_PATH = FIXTURE_DIR / "demo_results.json"
LISTING_OUTPUT_PATH = FIXTURE_DIR / "listing" / "demo_results.json"
COUNTED_TABLES = ("equipment", "maintenance_request", "part", "maintenance_record", "correction",
                  "part_movement", "part_request", "close_draft", "sheet_row")

QUESTIONS = (
    ("q1", "R-003 장비는 어떤 정비를 받았나?", robot_history, {"equipment_id": "R-003"}),
    ("q2", "P-007 부품은 지금 어디에 있나?", part_location, {"part_id": "P-007"}),
    ("q3", "아직 열린 정비 요청은 무엇이고 닫는 문구 초안이 있나?", open_issues, {}),
    ("q4", "정비 뒤 10일 안에 같은 증상이 다시 생긴 장비는?", recurrence_check,
     {"window_days": RECURRENCE_WINDOW_DAYS}),
    ("q5", "정비 시트와 정비 요청이 어긋난 곳은?", find_mismatch, {}),
    ("q6", "2025-03-31까지 받지 못한 부품 신청은?", waiting_parts, {"as_of": DEMO_AS_OF}),
)


def table_counts(db_path):
    conn = connect_readonly(db_path)
    try:
        return {table: run_sql(conn, f"SELECT COUNT(*) AS n FROM {table}")[0]["n"]
                for table in COUNTED_TABLES}
    finally:
        conn.close()


def build_results(db_path=None, build_dir=None):
    source = resolve_db_path(db_path)
    os.environ[DB_PATH_ENV] = str(source)
    questions = [{"id": qid, "question": text, "tool": tool.__name__, "params": params,
                  "result": tool(**params)} for qid, text, tool, params in QUESTIONS]
    summary, _ = run_pipeline(source, DEMO_AS_OF, build_dir)
    return {"seed": SEED, "as_of": DEMO_AS_OF, "counts": table_counts(source),
            "questions": questions, "pipeline": summary}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    results = build_results(argv[0] if argv else None)
    listing = build_listing_results()
    for path, value in ((OUTPUT_PATH, results), (LISTING_OUTPUT_PATH, listing)):
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{path}: 질문 {len(value['questions'])}개, 파이프라인 {value['pipeline']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
