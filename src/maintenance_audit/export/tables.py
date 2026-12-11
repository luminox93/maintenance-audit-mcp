"""내보낼 표 만들기. 엑셀 통합 문서와 Tableau CSV가 같은 표를 쓴다.

표는 (칸 이름 목록, 행 목록) 꼴이다. 행은 칸 이름 순서의 값 목록이다.
모든 표는 긴 꼴(한 행 = 한 사건 또는 한 단계)이다.
"""

import os
from contextlib import contextmanager
from dataclasses import dataclass

from ..constants import DB_PATH_ENV, DEMO_AS_OF, RECURRENCE_WINDOW_DAYS
from ..db import resolve_db_path
from ..pipeline.run import run_pipeline
from ..tools import find_mismatch, recurrence_check
from .constants import SCENARIO_WITH_CHECK, SCENARIO_WITHOUT_CHECK

PIPELINE_COLUMNS = ["scenario", "stage_order", "stage", "count"]
MISMATCH_COLUMNS = ["kind", "row_no", "request_id", "sheet_value", "request_value"]
RECURRENCE_COLUMNS = ["equipment_id", "symptom", "first_request_id", "next_request_id",
                      "first_performed_date", "next_opened_date", "gap_days"]
CLOSE_TEXT_COLUMNS = ["request_id", "failure_kind"]


@dataclass
class Table:
    columns: list
    rows: list

    def as_values(self):
        """머리 행을 붙인 2차원 값 목록(엑셀 칸 쓰기 꼴)."""
        return [list(self.columns)] + [list(row) for row in self.rows]


@contextmanager
def _db_env(db_path):
    """MCP 도구 함수는 환경 변수로 데이터베이스를 고른다. 잠깐 바꾸고 되돌린다."""
    before = os.environ.get(DB_PATH_ENV)
    os.environ[DB_PATH_ENV] = str(resolve_db_path(db_path))
    try:
        yield
    finally:
        if before is None:
            os.environ.pop(DB_PATH_ENV, None)
        else:
            os.environ[DB_PATH_ENV] = before


def pipeline_table(summary):
    """파이프라인 요약을 단계별 수 긴 꼴로 편다. 검사 있음·없음 두 갈래를 나란히 둔다."""
    judge, check = summary["judge"], summary["check"]
    with_check = [("drafts", summary["drafts"]), ("judge_close", judge["close"]),
                  ("judge_hold", judge["hold"]), ("check_passed", check["passed"]),
                  ("check_failed", check["failed"]), ("executed", summary["executed"]),
                  ("wrong_executions", summary["post_check"]["wrong_executions"])]
    without = summary["without_check"]
    without_check = [("drafts", summary["drafts"]), ("judge_close", judge["close"]),
                     ("executed", without["executed"]),
                     ("wrong_executions", without["wrong_executions"])]
    rows = []
    for scenario, stages in ((SCENARIO_WITH_CHECK, with_check),
                             (SCENARIO_WITHOUT_CHECK, without_check)):
        rows += [[scenario, order, stage, count]
                 for order, (stage, count) in enumerate(stages, start=1)]
    return Table(PIPELINE_COLUMNS, rows)


def close_text_table(checks):
    """닫는 문구 검사에서 틀린 곳 하나마다 한 행."""
    rows = [[c["request_id"], kind] for c in checks for kind in c["failures"]]
    return Table(CLOSE_TEXT_COLUMNS, rows)


def mismatch_table(result):
    return Table(MISMATCH_COLUMNS, [[row[c] for c in MISMATCH_COLUMNS] for row in result["rows"]])


def recurrence_table(result):
    rows = [[r["equipment_id"], r["symptom"], r["first_request_id"], r["next_request_id"],
             r["first_performed_at"][:10], r["next_opened_at"][:10], r["gap_days"]]
            for r in result["rows"]]
    return Table(RECURRENCE_COLUMNS, rows)


def build_tables(db_path=None, build_dir=None, as_of=DEMO_AS_OF):
    """파이프라인을 한 번 돌리고 도구 두 개를 불러 표 네 개를 돌려준다."""
    with _db_env(db_path):
        summary, detail = run_pipeline(db_path, as_of, build_dir, opinion=False)
        mismatch = find_mismatch()
        recurrence = recurrence_check(window_days=RECURRENCE_WINDOW_DAYS)
    return {
        "pipeline": pipeline_table(summary),
        "close_text": close_text_table(detail["checks"]),
        "mismatch": mismatch_table(mismatch),
        "recurrence": recurrence_table(recurrence),
    }
