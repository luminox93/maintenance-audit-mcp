"""데모 페이지 끝에서 끝 확인 중 '문구 검사'·'질문하기'·'장부 값 바꾸기' 탭(분야 하나씩).

페이지에서 값을 바꿔 결과를 읽고(원본 JSON 칸), 같은 입력을 이 컴퓨터에서 같은 연결 모듈로
직접 돌린 값(page_python.run_calls)과 견준다. 저장된 질문은 demo_results.json과도 견준다.
"""

import json

from page_python import run_calls

DOMAIN = {
    "maintenance": {"close": "demo_close", "changed_arg": ("q4", "window_days", "30"),
                    "ledger_column": "equipment_id", "ledger_values": ("R-001", "R-002"),
                    "immutable": "immutable: maintenance_record"},
    "listing": {"close": "demo_listing_close", "changed_arg": ("l4", "min_count", "2"),
                "ledger_column": "product_id", "ledger_values": ("S-0001", "S-0002"),
                "immutable": "immutable: review_record"},
}


def _dump(value):
    return json.dumps(value, ensure_ascii=False)[:300]


def _page_examples(c, domain):
    return c.js(f"Demo.examples({json.dumps(domain)})")


def check_close(c, domain, planted_wrong):
    """초안마다 검사(실제 실행) = 직접 실행, 걸린 칸 = planted. 바꿔 보기·직접 고치기·되돌리기."""
    cfg = DOMAIN[domain]
    c.js("Demo.selectTab('close'); true")
    first = c.js("document.getElementById('close-ticket').value")
    page, calls = [], []
    for check in _page_examples(c, domain)["close"]["checks"]:
        raw = c.act([("set", "#close-ticket", check["request_id"])], "#close-result")
        page.append((f"초안 {check['request_id']}", raw))
        calls.append([cfg["close"], "check_text", check["request_id"], check["text"]])
        c.expect(f"[{domain}] 문구 검사 초안 {check['request_id']} 실제 실행 = 저장된 결과", raw == check, _dump(raw))
        if check["request_id"] in planted_wrong:
            want = planted_wrong[check["request_id"]]
            c.expect(f"[{domain}] 문구 검사 초안 {check['request_id']} 걸린 칸 {want} = planted.json",
                     raw.get("failures") == want, _dump(raw))
    raw = c.act([("set", "#close-ticket", first)], "#close-result")
    original = raw.get("text")
    c.expect(f"[{domain}] 처음 티켓 {first} 초안 통과", raw.get("passed") is True, _dump(raw))
    mutations = c.js("Array.from(document.querySelectorAll('#close-mutations [data-mutation]'))"
                     ".map(b => b.dataset.mutation).filter(m => m !== 'undo')")
    for mutation in mutations:
        raw = c.act([("click", f'#close-mutations [data-mutation="{mutation}"]')], "#close-result")
        c.expect(f"[{domain}] 바꿔 보기 {mutation} → 문구 바뀜·걸림",
                 raw.get("text") != original and raw.get("passed") is False, _dump(raw))
        page.append((f"바꿔 보기 {mutation}", raw))
        calls.append([cfg["close"], "check_text", first, raw.get("text")])
        raw = c.act([("click", '#close-mutations [data-mutation="undo"]')], "#close-result")
        c.expect(f"[{domain}] 되돌리기 → 통과", raw.get("text") == original and raw.get("passed") is True, _dump(raw))
    typed = original.replace(" | ", " | 손으로 고침 ", 1)
    raw = c.act([("set", "#close-text", typed)], "#close-result")
    c.expect(f"[{domain}] 문구를 직접 고침(입력 멈춘 뒤 검사) → 걸림", raw.get("text") == typed
             and raw.get("passed") is False, _dump(raw))
    page.append(("직접 고침", raw))
    calls.append([cfg["close"], "check_text", first, typed])
    for (name, got), want in zip(page, run_calls(calls)):
        c.expect(f"[{domain}] 문구 검사 {name} = 직접 실행", got == want, _dump(got) + " ≠ " + _dump(want))
    check_close_odd_separator(c, domain, original)
    c.act([("set", "#close-ticket", first)], "#close-result")


def check_close_odd_separator(c, domain, original):
    """막대 앞뒤 빈칸을 둘로 늘리면 안내 줄이 보이고, 바꿀 수 없는 바꿔 보기는 까닭을 한 줄로 알린다."""
    wide = original.replace(" | ", "  |  ")
    c.act([("set", "#close-text", wide)], "#close-result")
    hint = c.js("Array.from(document.querySelectorAll('#close-result .aside')).map(p => p.textContent).join(' ')")
    c.expect(f"[{domain}] 구분 기호 빈칸 둘 → '칸은 “ | ”로 나눈다' 안내", "칸은 “ | ”(빈칸 하나" in hint, hint)
    c.act([("set", "#close-text", "칸으로 나뉘지 않은 글")], "#close-result")
    blocked = c.js("(function () { var area = document.getElementById('close-text'), before = area.value;"
                   "document.querySelector('#close-mutations [data-mutation]').click();"
                   "return [area.value === before, document.getElementById('close-mutation-note').textContent]; })()")
    c.expect(f"[{domain}] 칸으로 나뉘지 않은 글에 바꿔 보기 → 글은 그대로, 까닭 한 줄",
             blocked[0] and blocked[1].startswith("바꾸지 못함: 문구가 “ | ”로 나눈 5칸이 아니라"), _dump(blocked))
    c.act([("click", '#close-mutations [data-mutation="undo"]')], "#close-result")
    c.expect(f"[{domain}] 되돌리면 까닭 줄이 지워짐",
             c.js("document.getElementById('close-mutation-note').textContent") == "")


def check_ask(c, domain, results):
    """저장된 질문 = demo_results.json, 덧붙인 질문과 인자를 바꾼 실행 = 직접 실행."""
    c.js("Demo.selectTab('ask'); true")
    for q in results["questions"]:
        raw = c.act([("click", f'#ask-pills [data-question="{q["id"]}"]')], "#ask-result")
        c.expect(f"[{domain}] 질문 {q['id']} {raw.get('call')} = demo_results.json",
                 raw.get("result") == q["result"], _dump(raw))
    extras = c.js("Demo.current().extraQuestions")
    page, calls = [], []
    for q in extras:
        raw = c.act([("click", f'#ask-pills [data-question="{q["id"]}"]')], "#ask-result")
        page.append((q["id"], raw))
        calls.append(["demo_tools", "call_tool", q["tool"], json.dumps({k: str(v) for k, v in q["params"].items()})])
    qid, name, value = DOMAIN[domain]["changed_arg"]
    stored = next(q for q in results["questions"] if q["id"] == qid)
    raw = c.act([("click", f'#ask-pills [data-question="{qid}"]'), ("set", f"#ask-param-{name}", value),
                 ("click", "#ask-run")], "#ask-result")
    c.expect(f"[{domain}] 질문 {qid} 인자 {name}={value}로 바꿈 → 결과 바뀜", raw.get("result") != stored["result"], _dump(raw))
    page.append((f"{qid} {name}={value}", raw))
    calls.append(["demo_tools", "call_tool", stored["tool"], json.dumps({name: value})])
    for (label, got), want in zip(page, run_calls(calls)):
        c.expect(f"[{domain}] 질문 {label} = 직접 실행", got == want, _dump(got) + " ≠ " + _dump(want))
    c.expect(f"[{domain}] 틀린 입력 질문 → invalid_input",
             (page[-2][1].get("result") or {}).get("error") == "invalid_input", _dump(page[-2][1]))


def check_ledger(c, domain, results):
    """시트 한 칸을 고치면 어긋남 찾기에 그 행이 잡힘(= 직접 실행), 불변 표 고치기는 트리거 오류, 처음으로."""
    cfg = DOMAIN[domain]
    c.js("Demo.selectTab('ledger'); true")
    c.expect(f"[{domain}] 장부 탭을 열면 첫 결과가 저절로 실제 실행으로 바뀜", c.js("window.__check.waitLive('#ledger-result')"))
    marks = c.js("document.querySelectorAll('#ledger-result tr.picked').length")
    c.expect(f"[{domain}] 장부 저장된 결과: 고치기 전에는 '방금 고친 행' 표시 없음", marks == 0, str(marks))
    stored = next(q for q in results["questions"] if q["tool"].endswith("mismatch"))
    flagged = {r["row_no"] for r in stored["result"]["rows"]}
    rows = _page_examples(c, domain)["ledger"]["rows"]
    row = next(r for r in rows if r["row_no"] not in flagged and r["request_id"])
    column = cfg["ledger_column"]
    value = next(v for v in cfg["ledger_values"] if v != row[column])
    raw = c.act([("set", "#ledger-row", str(row["row_no"])), ("set", f"#ledger-field-{column}", value),
                 ("click", "#ledger-save")], "#ledger-result")
    caught = [r for r in (raw.get("result") or {}).get("rows", []) if r["row_no"] == row["row_no"]]
    c.expect(f"[{domain}] 장부 {row['row_no']}행 {column}={value} 고침 → 어긋남 찾기에 그 행이 잡힘",
             len(caught) == 1 and caught[0]["sheet_value"] == value, _dump(raw))
    saved = raw
    raw = c.act([("click", "#ledger-immutable")], "#ledger-result")
    c.expect(f"[{domain}] 원본 불변 표 고치기 → {cfg['immutable']}",
             (raw.get("raised") or {}).get("message") == cfg["immutable"], _dump(raw))
    immutable = raw
    raw = c.act([("click", "#ledger-reset")], "#ledger-result")
    c.expect(f"[{domain}] 처음으로 → 어긋남 = demo_results.json", raw.get("result") == stored["result"], _dump(raw))
    values = c.js("Object.fromEntries(Array.from(document.querySelectorAll('#ledger-fields [data-edit]'))"
                  ".map(i => [i.dataset.edit, i.value]))")
    c.expect(f"[{domain}] 처음으로 → 입력 칸도 원래 값", values.get(column) == row[column], str(values))
    wanted = run_calls([["demo_ledger", "save", domain, row["row_no"], json.dumps(saved.get("saved", {}))],
                        ["demo_ledger", "try_immutable", domain], ["demo_ledger", "reset", domain],
                        ["demo_ledger", "find", domain]])
    c.expect(f"[{domain}] 장부 고침 결과 = 직접 실행", saved == wanted[0], _dump(saved))
    c.expect(f"[{domain}] 불변 표 오류 = 직접 실행", immutable == wanted[1], _dump(immutable))
    c.expect(f"[{domain}] 처음으로 결과 = 직접 실행", raw == wanted[3], _dump(raw))
    check_ledger_blank_request(c, domain, row)


def check_ledger_blank_request(c, domain, row):
    """요청 번호를 비우면 행 번호 없는 '시트에 없음'이 새로 생긴다. 그 줄을 '방금 고친 결과로 생긴 어긋남'으로 표시한다."""
    raw = c.act([("set", "#ledger-row", str(row["row_no"])), ("set", "#ledger-field-request_id", ""),
                 ("click", "#ledger-save")], "#ledger-result")
    changes = raw.get("changes") or {}
    rows = (raw.get("result") or {}).get("rows", [])
    made = [rows[i] for i in changes.get("new_rows", [])]
    marked = c.js("Array.from(document.querySelectorAll('#ledger-result tbody tr'))"
                  ".filter(tr => tr.cells[0].textContent === '방금 고친 결과로 생긴 어긋남').length")
    line = c.js("document.querySelector('#ledger-result .count').textContent")
    # 검사 7차 5-3: 상품 정보 검수에서 요청 번호를 비우면 행 번호 없는 '운영 시트에 없음'이 는다
    must_grow = domain == "listing"
    c.expect(f"[{domain}] 장부 {row['row_no']}행 요청 번호 비움 → 새 어긋남 {len(made)}건을 표시",
             (not must_grow or any(r["row_no"] is None for r in made)) and marked == len(made)
             and not (made and "어긋남이 아니다" in line)
             and f"고치기 전 {changes.get('before_count')}건" in line, f"{line} {marked} {_dump(changes)}")
    c.act([("click", "#ledger-reset")], "#ledger-result")
