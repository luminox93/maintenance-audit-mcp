"""파이프라인 한 번 돌리기: python -m maintenance_audit.listing.pipeline.run

판정 → 검사 → 실행 → 사후 검사를 돌린다. 전후 비교를 위해
"검사 없이 판정 승인·반려 건을 모두 실행했다면"도 따로 복사본에서 돌린다.
"""

import json
import sys
from collections import Counter
from pathlib import Path

from ...constants import (DEMO_AS_OF, LISTING_PIPELINE_DB_NAME,
                          LISTING_PIPELINE_WITHOUT_CHECK_DB_NAME, PIPELINE_BUILD_DIR,
                          VERDICT_APPROVE, VERDICT_HOLD, VERDICT_REJECT)
from ...db import REPO_ROOT
from ..db import connect_listing_readonly, resolve_listing_db_path
from .check import ACTIONABLE, check
from .execute import execute, post_check
from .judge import judge


def run_pipeline(db_path=None, as_of=DEMO_AS_OF, build_dir=None):
    """결과 요약(demo_results.json의 pipeline 칸 꼴)과 단계별 상세를 돌려준다."""
    source = resolve_listing_db_path(db_path)
    build = Path(build_dir) if build_dir else REPO_ROOT / PIPELINE_BUILD_DIR
    conn = connect_listing_readonly(source)
    try:
        decisions = judge(conn, as_of)
    finally:
        conn.close()
    checks = check(source, decisions, as_of)
    passed_ids = [c["request_id"] for c in checks if c["passed"]]
    executed = execute(source, passed_ids, build / LISTING_PIPELINE_DB_NAME, as_of)
    after = post_check(build / LISTING_PIPELINE_DB_NAME, executed, as_of)

    actionable = [d["request_id"] for d in decisions if d["verdict"] in ACTIONABLE]
    unchecked_db = build / LISTING_PIPELINE_WITHOUT_CHECK_DB_NAME
    unchecked = execute(source, actionable, unchecked_db, as_of)
    unchecked_after = post_check(unchecked_db, unchecked, as_of)

    verdicts = Counter(d["verdict"] for d in decisions)
    kinds = Counter(kind for c in checks for kind in c["failures"])
    summary = {
        "drafts": len(decisions),
        "judge": {key: verdicts.get(key, 0)
                  for key in (VERDICT_APPROVE, VERDICT_REJECT, VERDICT_HOLD)},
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
