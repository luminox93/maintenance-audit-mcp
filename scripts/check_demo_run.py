"""데모 페이지 끝에서 끝 확인 중 '파이프라인'·'SQL' 탭(분야 하나씩).

파이프라인: 두 단추의 결과 = demo_results.json·planted.json, 틀린 실행 0 대 실제 수, 건을 누르면 까닭.
SQL: 저장소 질의의 인자를 바꾼 실행과 자유 입력 = 직접 실행, 쓰기는 읽기 전용 연결이 막음,
끝없는 재귀 질의는 시간 한도 안에 멈추고 그 뒤에도 페이지가 돈다.
"""

import json
import time

from page_python import run_calls

DOMAIN = {
    "maintenance": {"pipeline": "demo_pipeline", "query": ("01_equipment_history.sql", "equipment_id", "R-007"),
                    "free_sql": "SELECT symptom, COUNT(*) AS request_count FROM maintenance_request\n"
                                "GROUP BY symptom ORDER BY request_count DESC, symptom;"},
    "listing": {"pipeline": "demo_listing_pipeline", "query": ("01_product_review_history.sql", "product_id", "S-0007"),
                "free_sql": "SELECT category_id, COUNT(*) AS product_count FROM product\n"
                            "GROUP BY category_id ORDER BY product_count DESC, category_id;"},
}
ENDLESS_SQL = "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) SELECT count(*) FROM c"
# 시간 한도(2.5초)에 받기·그리기 여유를 더한 값. 이보다 오래 걸리면 한도가 듣지 않은 것으로 본다.
ENDLESS_MAX_SECONDS = 6


def _dump(value):
    return json.dumps(value, ensure_ascii=False)[:300]


def _without_time(reply):
    return {k: v for k, v in reply.items() if k != "elapsed_ms"}


def check_pipeline(c, domain, results, wrong, holds):
    """wrong: {요청 번호: 걸린 칸 목록}, holds: {요청 번호: 보류 까닭}(planted.json)."""
    c.js("Demo.selectTab('pipeline'); true")
    stored = c.js("document.querySelector('#pipeline-result .score').textContent")
    want_line = f"틀린 실행 {results['pipeline']['without_check']['wrong_executions']}건"
    c.expect(f"[{domain}] 파이프라인 저장된 결과 줄", want_line in stored, stored)
    c.expect(f"[{domain}] 파이프라인 탭을 열면 첫 요약이 저절로 실제 실행으로 바뀜",
             c.js("window.__check.waitLive('#pipeline-result')"))
    raw = c.act([("click", "#pipeline-checked")], "#pipeline-result")
    pressed = c.js("(function () { var c = document.querySelector('#pipeline-result .chosen');"
                   "return ['checked', 'unchecked'].map(m => document.getElementById('pipeline-' + m)"
                   ".getAttribute('aria-pressed')).join(',') + ' ' + (c ? c.dataset.mode : ''); })()")
    c.expect(f"[{domain}] 검사 넣고 실행 단추만 눌린 상태·그 줄에 '지금 보는 결과'", pressed == "true,false checked"
             and c.js("document.querySelectorAll('#pipeline-result .score .now').length") == 1, pressed)
    c.expect(f"[{domain}] 검사 넣고 실행 요약 = demo_results.json", raw.get("summary") == results["pipeline"],
             _dump(raw.get("summary")))
    failed = {r["request_id"]: r["check_failures"] for r in raw.get("rows", []) if r["check_passed"] is False}
    c.expect(f"[{domain}] 검사에서 걸린 건 = planted.json", failed == wrong, str(failed))
    held = {r["request_id"]: r["reasons"] for r in raw.get("rows", []) if r["verdict"] == "hold"}
    c.expect(f"[{domain}] 보류 건 = planted.json", held == {k: [v] for k, v in holds.items()}, str(held))
    want = run_calls([[DOMAIN[domain]["pipeline"], "run"]])[0]
    c.expect(f"[{domain}] 파이프라인 결과 = 직접 실행", _without_time(raw) == _without_time(want), _dump(raw))
    raw = c.act([("click", "#pipeline-unchecked")], "#pipeline-result")
    shown = c.js("Array.from(document.querySelectorAll('#pipeline-result .cases .step.bad'))"
                 ".filter(s => s.textContent === '틀린 실행').length")
    expected = results["pipeline"]["without_check"]["wrong_executions"]
    c.expect(f"[{domain}] 검사 없이 실행 → 건별 '틀린 실행' {expected}건", shown == expected, str(shown))
    first = sorted(wrong)[0]
    text = c.js(f"(function () {{ var b = document.querySelector('#pipeline-result [data-case=\"{first}\"]');"
                "b.click(); return b.parentNode.textContent; })()")
    c.expect(f"[{domain}] 건 {first}을 누르면 까닭과 초안", "틀리게 저장된 곳" in text, text)


def check_sql(c, domain):
    cfg = DOMAIN[domain]
    c.js("Demo.selectTab('sql'); true")
    name, param, value = cfg["query"]
    raw = c.act([("click", f'#sql-pills [data-example="{name}"]'), ("set", f"#sql-param-{param}", value),
                 ("click", "#sql-run")], "#sql-result")
    sql = c.js("document.getElementById('sql-text').value")
    free = c.act([("set", "#sql-text", cfg["free_sql"]), ("click", "#sql-run")], "#sql-result")
    blocked = c.act([("click", '#sql-pills [data-example="delete-readonly"]')], "#sql-result")
    started = time.monotonic()
    endless = c.act([("set", "#sql-text", ENDLESS_SQL), ("click", "#sql-run")], "#sql-result")
    took = time.monotonic() - started
    shown = c.js("document.querySelector('#sql-result .verdict').textContent")
    c.expect(f"[{domain}] SQL 끝없는 재귀 질의 → 시간 한도로 멈춤({took:.1f}초)", endless.get("time_limited") is True
             and took < ENDLESS_MAX_SECONDS and "시간 한도" in shown, f"{took:.1f}초 {shown} {_dump(endless)}")
    raised = blocked.get("raised") or {}
    c.expect(f"[{domain}] SQL 지워 보기 → 읽기 전용 연결이 막음", raised.get("type") == "sqlite3.OperationalError"
             and "readonly" in raised.get("message", ""), _dump(blocked))
    want = run_calls([["demo_sql", "run_sql", sql, json.dumps({param: value}), "readonly", domain],
                      ["demo_sql", "run_sql", cfg["free_sql"], "{}", "readonly", domain]])
    c.expect(f"[{domain}] SQL {name}({param}={value}) = 직접 실행", raw.get("count", 0) > 0
             and _without_time(raw) == _without_time(want[0]), _dump(raw))
    c.expect(f"[{domain}] SQL 자유 입력 = 직접 실행", free.get("count", 0) > 0
             and _without_time(free) == _without_time(want[1]), _dump(free))
    again = c.act([("set", "#sql-text", cfg["free_sql"]), ("click", "#sql-run")], "#sql-result")
    c.expect(f"[{domain}] SQL 시간 한도로 멈춘 뒤에도 같은 질의가 돈다", _without_time(again) == _without_time(want[1]),
             _dump(again))
