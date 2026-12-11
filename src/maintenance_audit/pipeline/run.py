"""파이프라인 한 번 돌리기: python -m maintenance_audit.pipeline.run

판정 → 검사 → 실행 → 사후 검사를 돌린다. 전후 비교를 위해
"검사 없이 판정 close 건을 모두 실행했다면"도 따로 복사본에서 돌린다.
"""

import json
import sys
from collections import Counter
from pathlib import Path

from ..constants import (
    DEMO_AS_OF,
    PIPELINE_BUILD_DIR,
    PIPELINE_DB_NAME,
    PIPELINE_WITHOUT_CHECK_DB_NAME,
    VERDICT_CLOSE,
    VERDICT_HOLD,
)
from ..db import REPO_ROOT, connect_readonly, resolve_db_path
from .check import check
from .execute import execute, post_check
from .judge import judge


def run_pipeline(db_path=None, as_of=DEMO_AS_OF, build_dir=None, opinion=None):
    """결과 요약(demo_results.json의 pipeline 칸 꼴)과 단계별 상세를 돌려준다."""
    source = resolve_db_path(db_path)
    build = Path(build_dir) if build_dir else REPO_ROOT / PIPELINE_BUILD_DIR
    conn = connect_readonly(source)
    try:
        decisions = judge(conn, as_of)
    finally:
        conn.close()
    checks = check(source, decisions, opinion=opinion)
    passed_ids = [c["request_id"] for c in checks if c["passed"]]
    executed = execute(source, passed_ids, build / PIPELINE_DB_NAME, as_of)
    after = post_check(build / PIPELINE_DB_NAME, executed)

    close_ids = [d["request_id"] for d in decisions if d["verdict"] == VERDICT_CLOSE]
    unchecked = execute(source, close_ids, build / PIPELINE_WITHOUT_CHECK_DB_NAME, as_of)
    unchecked_after = post_check(build / PIPELINE_WITHOUT_CHECK_DB_NAME, unchecked)

    kinds = Counter(kind for c in checks for kind in c["failures"])
    summary = {
        "drafts": len(decisions),
        "judge": {"close": len(close_ids),
                  "hold": sum(d["verdict"] == VERDICT_HOLD for d in decisions)},
        "check": {"passed": len(passed_ids), "failed": len(checks) - len(passed_ids),
                  "failures_by_kind": dict(sorted(kinds.items()))},
        "executed": len(executed),
        "post_check": {"wrong_executions": after["wrong_executions"]},
        "without_check": {"executed": len(unchecked),
                          "wrong_executions": unchecked_after["wrong_executions"]},
    }
    detail = {"decisions": decisions, "checks": checks, "executed": executed}
    return summary, detail


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    summary, _ = run_pipeline(db_path=argv[0] if argv else None)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
