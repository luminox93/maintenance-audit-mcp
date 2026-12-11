"""데모 페이지 끝에서 끝 확인 중 상품 정보 검수 분야와 두 번째 판정기 절.

check_demo_page.py가 정비 기록 분야를 확인한 뒤 부른다. 같은 실험대 요소(같은 id)를
분야만 바꿔 누르고, 결과를 data/fixtures/listing/의 demo_results.json·planted.json과 견준다.
"""

import json

LISTING_QUERY = "01_product_review_history.sql"
WRONG_INPUTS = {"wrong-1": "S-31", "wrong-2": "11", "wrong-3": "2025-02-30"}
PIPELINE_COPIES = 2


def switch_domain(c, domain):
    c.js(f"window.__check.click('#domain-{domain}'); true")
    return c.js("document.documentElement.getAttribute('data-domain')")


def _tools(c, results):
    for q in results["questions"]:
        raw = c.act([("click", f'#tool-examples [data-example="{q["id"]}"]')], "#tool-result")
        c.expect(f"상품 도구 {q['id']} {raw.get('call')} = demo_results.json",
                 raw.get("result") == q["result"], json.dumps(raw, ensure_ascii=False)[:300])
    for key, needle in WRONG_INPUTS.items():
        raw = c.act([("click", f'#tool-wrong-examples [data-example="{key}"]')], "#tool-result")
        result = raw.get("result") or {}
        c.expect(f"상품 틀린 입력 {needle} → invalid_input", result.get("error") == "invalid_input"
                 and needle in result.get("detail", ""), json.dumps(raw, ensure_ascii=False)[:300])


def _sql(c, results):
    raw = c.act([("set", "#sql-preset", LISTING_QUERY), ("set", "#sql-param-product_id", "S-0031"),
                 ("click", "#sql-run")], "#sql-result")
    rows = [dict(zip(raw.get("columns", []), row)) for row in raw.get("rows", [])]
    c.expect("상품 SQL 질의 01(S-0031) = 도구 l1 결과", rows == results["questions"][0]["result"]["rows"],
             json.dumps(raw, ensure_ascii=False)[:300])
    raw = c.act([("click", '#sql-examples [data-example="delete-readonly"]')], "#sql-result")
    raised = raw.get("raised") or {}
    c.expect("상품 읽기 전용 연결 DELETE 실패", raised.get("type") == "sqlite3.OperationalError"
             and "readonly" in raised.get("message", ""), json.dumps(raw))
    raw = c.act([("click", '#sql-examples [data-example="update-practice"]')], "#sql-result")
    raised = raw.get("raised") or {}
    c.expect("상품 연습 복사본 UPDATE → 불변 트리거 오류",
             raised.get("message") == "immutable: review_record", json.dumps(raw))


def _close(c, planted):
    for item in planted["wrong_decisions"]:
        rid = item["request_id"]
        raw = c.act([("set", "#close-draft", rid), ("click", "#close-run")], "#close-result")
        c.expect(f"판정 검사기 {rid} 걸림 {item['failures']}",
                 raw.get("passed") is False and raw.get("failures") == item["failures"], json.dumps(raw))
        raw = c.act([("click", "#close-fill-expected"), ("click", "#close-run")], "#close-result")
        c.expect(f"판정 검사기 {rid} 맞는 값 채우기 → 통과", raw.get("passed") is True, json.dumps(raw))
        raw = c.act([("click", "#close-restore"), ("click", "#close-run")], "#close-result")
        c.expect(f"판정 검사기 {rid} 원래 초안으로 → 다시 걸림", raw.get("passed") is False, json.dumps(raw))
    for rid in planted["correct_drafts"]:
        raw = c.act([("set", "#close-draft", rid), ("click", "#close-run")], "#close-result")
        c.expect(f"판정 검사기 맞는 초안 {rid} 통과", raw.get("passed") is True, json.dumps(raw))


def _pipeline(c, results, planted):
    for attempt in ("처음", "처음 상태로 뒤 다시"):
        raw = c.act([("click", "#pipeline-run")], "#pipeline-live")
        c.expect(f"상품 파이프라인({attempt}) 요약 = demo_results.json",
                 raw.get("summary") == results["pipeline"], json.dumps(raw.get("summary")))
        failed = sorted((r["request_id"], r["check_failures"]) for r in raw.get("rows", [])
                        if r["check_passed"] is False)
        expected = sorted((w["request_id"], w["failures"]) for w in planted["wrong_decisions"])
        c.expect(f"상품 파이프라인({attempt}) 걸린 건 = planted.json", failed == expected, str(failed))
        holds = sorted((r["request_id"], r["reasons"]) for r in raw.get("rows", []) if r["verdict"] == "hold")
        want = sorted((h["request_id"], [h["reason"]]) for h in planted["judge_holds"])
        c.expect(f"상품 파이프라인({attempt}) 보류 건 = planted.json", holds == want, str(holds))
        raw = c.act([("click", "#pipeline-reset")], "#pipeline-live")
        c.expect(f"상품 파이프라인({attempt}) 처음 상태로 → 복사본 2개 지움",
                 len(raw.get("removed", [])) == PIPELINE_COPIES, json.dumps(raw))


def check_listing(c, results, planted):
    c.expect("분야 바꾸기 → 상품 정보 검수", switch_domain(c, "listing") == "listing")
    ids = c.js("Array.from(document.querySelectorAll('#question-list input')).map(i => i.value)")
    c.expect("상품 저장된 결과 질문 l1~l6", ids == [q["id"] for q in results["questions"]], str(ids))
    _tools(c, results)
    _sql(c, results)
    _close(c, planted)
    _pipeline(c, results, planted)
    c.expect("분야 되돌리기 → 정비 기록", switch_domain(c, "maintenance") == "maintenance")
    raw = c.act([("click", '#tool-examples [data-example="q1"]')], "#tool-result")
    c.expect("되돌린 뒤 정비 도구 q1 실행", (raw.get("result") or {}).get("count", 0) > 0, json.dumps(raw)[:200])


def check_second_opinion(c, opinion, jev):
    """두 번째 판정기 표의 행 수와 요약 문장의 수치가 결과 파일과 같은지 본다."""
    base = next(a for a in opinion["attempts"] if a["id"] == "baseline")
    rows = c.js("document.querySelectorAll('#opinion-cases tbody tr').length")
    c.expect("두 번째 판정기 건별 표 = 결과 파일 건수", rows == len(base["drafts"]), str(rows))
    wrong = [d for d in base["drafts"] if not d["rule_correct"]]
    missed = sum(1 for d in wrong if d["model_says_correct"])
    text = c.js("document.getElementById('opinion-summary').textContent")
    needle = f"틀린 문구 {len(wrong)}건 중 {missed}건을 놓쳤다"
    c.expect(f"두 번째 판정기 요약 '{needle}'", needle in text, text)
    attempts = c.js("document.querySelectorAll('#opinion-attempts tbody tr').length")
    c.expect("두 번째 판정기 시도 표 = 결과 파일 시도 수", attempts == len(opinion["attempts"]), str(attempts))
    jev_text = c.js("document.getElementById('opinion-jev-text').textContent")
    jev_parts = [f"{a['id']} 규칙과 같음 {a['summary']['agree_with_rule']}" for a in jev["attempts"]]
    c.expect("두 번째 판정기 Jev 비교 한 줄 = Jev 결과 파일", all(p in jev_text for p in jev_parts), jev_text)
