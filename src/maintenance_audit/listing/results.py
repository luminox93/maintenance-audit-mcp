"""상품 정보 검수 결과 요약 data/fixtures/listing/demo_results.json의 내용을 만든다.

질문 6개는 MCP 도구 함수를 그대로 불러 답을 얻고, 파이프라인 요약을 붙인다.
"""

import os

from ..constants import (DEMO_AS_OF, LISTING_DB_PATH_ENV, LISTING_DEMO_PRODUCT_ID,
                         LISTING_SEED, REPEAT_REJECT_MIN_COUNT)
from ..db import run_sql
from .db import connect_listing_readonly, resolve_listing_db_path
from .pipeline.run import run_pipeline
from .sample.dataset import SOURCE_TABLES
from .tools import (listing_document_status, listing_pending_reviews, listing_product_history,
                    listing_repeat_rejections, listing_sheet_mismatch,
                    listing_supplement_waiting)

QUESTIONS = (
    ("l1", f"{LISTING_DEMO_PRODUCT_ID} 상품은 어떤 검수를 받았나?", listing_product_history,
     {"product_id": LISTING_DEMO_PRODUCT_ID}),
    ("l2", f"{DEMO_AS_OF} 기준으로 유효 기간이 지난 증빙 서류는?", listing_document_status,
     {"as_of": DEMO_AS_OF, "state": "expired"}),
    ("l3", "검수 대기 요청은 무엇이고 판정 문구 초안이 있나?", listing_pending_reviews, {}),
    ("l4", f"같은 공급사가 같은 사유로 {REPEAT_REJECT_MIN_COUNT}번 이상 반려된 곳은?",
     listing_repeat_rejections, {"min_count": REPEAT_REJECT_MIN_COUNT}),
    ("l5", "운영 시트와 등록 시스템이 어긋난 곳은?", listing_sheet_mismatch, {}),
    ("l6", f"{DEMO_AS_OF}까지 받지 못한 보완 서류는?", listing_supplement_waiting,
     {"as_of": DEMO_AS_OF}),
)


def table_counts(db_path):
    conn = connect_listing_readonly(db_path)
    try:
        return {table: run_sql(conn, f"SELECT COUNT(*) AS n FROM {table}")[0]["n"]
                for table in SOURCE_TABLES}
    finally:
        conn.close()


def build_listing_results(db_path=None, build_dir=None):
    source = resolve_listing_db_path(db_path)
    previous = os.environ.get(LISTING_DB_PATH_ENV)
    os.environ[LISTING_DB_PATH_ENV] = str(source)
    try:
        questions = [{"id": qid, "question": text, "tool": tool.__name__, "params": params,
                      "result": tool(**params)} for qid, text, tool, params in QUESTIONS]
    finally:
        if previous is None:
            os.environ.pop(LISTING_DB_PATH_ENV, None)
        else:
            os.environ[LISTING_DB_PATH_ENV] = previous
    summary, _ = run_pipeline(source, DEMO_AS_OF, build_dir)
    return {"seed": LISTING_SEED, "as_of": DEMO_AS_OF, "counts": table_counts(source),
            "questions": questions, "pipeline": summary}
