"""데모 페이지가 실행 환경을 받기 전에 먼저 그릴 저장된 결과: 연결 모듈을 이 컴퓨터에서 실제로 돌린 값.

- 문구 검사: 분야마다 초안 전부의 검사 결과(check_text), 바꿔 넣을 값 후보(candidates)
- 장부 값 바꿔 보기: 분야마다 시트 행 전부(rows)
페이지는 실행 환경이 준비되면 같은 함수를 브라우저 안에서 다시 부른다.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from page_python import run_calls  # noqa: E402

CLOSE_MODULES = {"maintenance": "demo_close", "listing": "demo_listing_close"}


def page_examples():
    listed = run_calls([[CLOSE_MODULES[d], "drafts"] for d in CLOSE_MODULES])
    drafts = dict(zip(CLOSE_MODULES, listed))
    calls = []
    for domain, module in CLOSE_MODULES.items():
        calls += [[module, "check_text", d["request_id"], d["draft_text"]] for d in drafts[domain]]
        calls += [[module, "candidates"], ["demo_ledger", "rows", domain]]
    results = iter(run_calls(calls))
    out = {}
    for domain in CLOSE_MODULES:
        checks = [next(results) for _ in drafts[domain]]
        candidates, ledger = next(results), next(results)
        out[domain] = {"close": {"checks": checks, "candidates": candidates},
                       "ledger": {"rows": ledger["rows"], "editable": ledger["editable"]}}
    return out
