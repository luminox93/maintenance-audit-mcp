"""데모 페이지 끝에서 끝 확인: 헤드리스 크롬으로 docs/index.html을 열어 실험대를 실제로 누른다.

사용: python scripts/check_demo_page.py [--shots 폴더]
확인: 실행 환경 켜기, 도구 6개 예시 = demo_results.json, 틀린 입력 오류 꼴, SQL 쓰기 실패,
불변 트리거 오류, 닫는 문구 검사기 통과·걸림(planted.json), 파이프라인 수치, 상품 정보 검수 분야의
같은 확인(check_demo_listing.py), 두 번째 판정기 표, 평가 절(check_demo_eval.py), 콘솔 오류 0,
오프라인일 때 저장된 결과 보기로 내려감. 인터넷(고정한 Pyodide 주소)이 필요하다.
--shots를 주면 좁은 화면(360px) 밝은·어두운 갈무리를 그 폴더에 둔다.
"""

import argparse
import base64
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdp_pipe import Chrome, CdpError  # noqa: E402
from check_demo_listing import check_listing, check_second_opinion  # noqa: E402
from check_demo_eval import check_eval  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
PAGE_PATH = REPO_ROOT / "docs" / "index.html"
FIXTURES = REPO_ROOT / "data" / "fixtures"
NARROW_WIDTH = 360
NARROW_HEIGHT = 800

# 페이지 안에서 쓰는 작은 조작 도구. 결과 칸의 data-state가 done이 될 때까지 기다린다.
HELPERS = r"""
window.__check = {
  wait: function (sel, ms) {
    return new Promise(function (resolve, reject) {
      var start = Date.now();
      (function poll() {
        var box = document.querySelector(sel);
        if (box && box.getAttribute("data-state") === "done") return resolve(true);
        if (Date.now() - start > (ms || 200000)) return reject(new Error("시간 초과: " + sel));
        setTimeout(poll, 50);
      })();
    });
  },
  raw: function (sel) { return JSON.parse(document.querySelector(sel + " [data-raw]").textContent); },
  click: function (sel) { document.querySelector(sel).click(); },
  set: function (sel, value) {
    var node = document.querySelector(sel);
    node.value = value;
    node.dispatchEvent(new Event("input", { bubbles: true }));
    node.dispatchEvent(new Event("change", { bubbles: true }));
  },
  act: async function (steps, box) {
    for (var i = 0; i < steps.length; i++) {
      var s = steps[i];
      if (s[0] === "click") this.click(s[1]); else this.set(s[1], s[2]);
      // 단계가 일을 시작했으면(busy) 끝날 때까지 기다린다
      if (box && document.querySelector(box).getAttribute("data-state") === "busy") await this.wait(box);
    }
    return box ? this.raw(box) : null;
  }
};
true
"""


class Checker:
    def __init__(self, chrome, session):
        self.chrome, self.session = chrome, session
        self.passed, self.failed = [], []

    def js(self, expression, timeout=240):
        return self.chrome.evaluate(self.session, expression, timeout)

    def act(self, steps, box):
        """steps: [("click", 선택자)] 또는 [("set", 선택자, 값)]. 단계마다 box가 done이 되길 기다린다."""
        return self.js(f"window.__check.act({json.dumps(steps)}, {json.dumps(box)})")

    def expect(self, name, ok, detail=""):
        (self.passed if ok else self.failed).append(name if ok else f"{name}: {detail}")
        print(("통과 " if ok else "실패 ") + name + ("" if ok else f" — {detail}"))


def wait_attribute(checker, name, values, timeout=240):
    # 막 이동한 쪽은 아직 문서 뿌리가 없을 수 있다(그때는 null로 읽고 다시 본다)
    expr = f"document.documentElement && document.documentElement.getAttribute({json.dumps(name)})"
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = checker.js(expr)
        if value in values:
            return value
        time.sleep(0.2)
    raise CdpError(f"{name}가 {values} 가운데 하나가 되지 않았다")


def check_tools(c, results):
    for q in results["questions"]:
        raw = c.act([("click", f'#tool-examples [data-example="{q["id"]}"]')], "#tool-result")
        c.expect(f"도구 {q['id']} {raw.get('call')} = demo_results.json", raw.get("result") == q["result"],
                 json.dumps(raw)[:300])
    wrong = {"wrong-1": "R-3", "wrong-2": "61", "wrong-3": "2025-02-30"}
    for key, needle in wrong.items():
        raw = c.act([("click", f'#tool-wrong-examples [data-example="{key}"]')], "#tool-result")
        result = raw.get("result") or {}
        c.expect(f"틀린 입력 {needle} → invalid_input", result.get("error") == "invalid_input"
                 and needle in result.get("detail", ""), json.dumps(raw)[:300])


def check_sql(c, results):
    raw = c.act([("set", "#sql-preset", "01_equipment_history.sql"),
                 ("set", "#sql-param-equipment_id", "R-003"), ("click", "#sql-run")], "#sql-result")
    rows = [dict(zip(raw.get("columns", []), row)) for row in raw.get("rows", [])]
    c.expect("SQL 질의 01(R-003) = 도구 q1 결과", rows == results["questions"][0]["result"]["rows"],
             json.dumps(raw)[:300])
    raw = c.act([("click", '#sql-examples [data-example="delete-readonly"]')], "#sql-result")
    raised = raw.get("raised") or {}
    c.expect("읽기 전용 연결 DELETE 실패", raised.get("type") == "sqlite3.OperationalError"
             and "readonly" in raised.get("message", ""), json.dumps(raw))
    raw = c.act([("click", '#sql-examples [data-example="update-practice"]')], "#sql-result")
    raised = raw.get("raised") or {}
    c.expect("연습 복사본 UPDATE → 불변 트리거 오류",
             raised.get("message") == "immutable: maintenance_record", json.dumps(raw))


def check_close(c, planted):
    for item in planted["wrong_close_texts"]:
        raw = c.act([("set", "#close-draft", item["request_id"]), ("click", "#close-run")],
                    "#close-result")
        c.expect(f"검사기 {item['request_id']} 걸림 {item['kind']}",
                 raw.get("passed") is False and raw.get("failures") == [item["kind"]], json.dumps(raw))
        raw = c.act([("click", "#close-fill-expected"), ("click", "#close-run")], "#close-result")
        c.expect(f"검사기 {item['request_id']} 맞는 값 채우기 → 통과", raw.get("passed") is True,
                 json.dumps(raw))
    raw = c.act([("click", "#close-restore"), ("click", "#close-run")], "#close-result")
    c.expect("검사기 원래 초안으로 → 다시 걸림", raw.get("passed") is False, json.dumps(raw))
    dependent = planted["correction_dependent_draft"]
    raw = c.act([("set", "#close-draft", dependent), ("click", "#close-run")], "#close-result")
    c.expect(f"검사기 정정 반영 초안 {dependent} 통과", raw.get("passed") is True, json.dumps(raw))


def check_pipeline(c, results, planted):
    for attempt in ("처음", "처음 상태로 뒤 다시"):
        raw = c.act([("click", "#pipeline-run")], "#pipeline-live")
        c.expect(f"파이프라인({attempt}) 요약 = demo_results.json", raw.get("summary") == results["pipeline"],
                 json.dumps(raw.get("summary")))
        failed = sorted((r["request_id"], r["check_failures"]) for r in raw.get("rows", [])
                        if r["check_passed"] is False)
        expected = sorted((w["request_id"], [w["kind"]]) for w in planted["wrong_close_texts"])
        c.expect(f"파이프라인({attempt}) 걸린 건 = planted.json", failed == expected, str(failed))
        holds = sorted((r["request_id"], r["reasons"]) for r in raw.get("rows", []) if r["verdict"] == "hold")
        want = sorted((h["request_id"], [h["reason"]]) for h in planted["judge_holds"])
        c.expect(f"파이프라인({attempt}) 보류 건 = planted.json", holds == want, str(holds))
        raw = c.act([("click", "#pipeline-reset")], "#pipeline-live")
        c.expect(f"파이프라인({attempt}) 처음 상태로 → 복사본 2개 지움", len(raw.get("removed", [])) == 2,
                 json.dumps(raw))


def shoot(chrome, session, path, dark):
    chrome.send("Emulation.setDeviceMetricsOverride", {"width": NARROW_WIDTH, "height": NARROW_HEIGHT,
                "deviceScaleFactor": 2, "mobile": True}, session)
    chrome.send("Emulation.setEmulatedMedia", {"features": [
        {"name": "prefers-color-scheme", "value": "dark" if dark else "light"}]}, session)
    size = chrome.send("Page.getLayoutMetrics", session=session)["cssContentSize"]
    shot = chrome.send("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": True,
                       "clip": {"x": 0, "y": 0, "width": NARROW_WIDTH, "height": size["height"],
                                "scale": 1}}, session)
    path.write_bytes(base64.b64decode(shot["data"]))
    return path


def run_online(chrome, fixtures, shots):
    results, planted = fixtures["maintenance"]
    session = chrome.open_page(PAGE_PATH.as_uri())
    c = Checker(chrome, session)
    wait_attribute(c, "data-ready", ("yes",), 30)
    c.js(HELPERS)
    c.expect("Pyodide 없이 저장된 결과 보기(질문 6개)",
             c.js("document.querySelectorAll('#question-list input').length") == 6)
    if shots:
        shoot(chrome, session, shots / "narrow-light-before.png", dark=False)
    started = time.monotonic()
    c.js("window.__check.click('#runtime-start'); true")
    state = wait_attribute(c, "data-runtime", ("ready", "failed"))
    seconds = time.monotonic() - started
    c.expect("실행 환경 준비", state == "ready", c.js("document.getElementById('runtime-status').textContent"))
    measured = c.js("document.documentElement.getAttribute('data-runtime-seconds')")
    print(f"첫 실행 준비까지: 바깥에서 잰 값 {seconds:.1f}초, 페이지가 잰 값 {measured}초")
    if state == "ready":
        check_tools(c, results)
        check_sql(c, results)
        check_close(c, planted)
        check_pipeline(c, results, planted)
        check_listing(c, *fixtures["listing"])
        c.act([("click", "#pipeline-run")], "#pipeline-live")
    check_second_opinion(c, fixtures["opinion"], fixtures["opinion_jev"])
    check_eval(c)
    errors = chrome.errors(session)
    c.expect("콘솔 오류 0", not errors, "; ".join(errors))
    if shots:
        print("갈무리:", shoot(chrome, session, shots / "narrow-dark-after.png", dark=True).name,
              shoot(chrome, session, shots / "narrow-light-after.png", dark=False).name)
    return c


def run_offline(chrome):
    """Pyodide 주소를 막고 열면 실패를 밝히고 저장된 결과 보기가 남는다."""
    session = chrome.open_page("about:blank")
    chrome.send("Network.setBlockedURLs", {"urls": ["*cdn.jsdelivr.net*"]}, session)
    chrome.send("Page.navigate", {"url": PAGE_PATH.as_uri()}, session)
    c = Checker(chrome, session)
    wait_attribute(c, "data-ready", ("yes",), 30)
    c.js(HELPERS)
    raw_text = c.js("window.__check.click('#tool-examples [data-example=\"q1\"]');"
                    "window.__check.wait('#tool-result').then(function () {"
                    "return document.getElementById('tool-result').textContent; })")
    state = c.js("document.documentElement.getAttribute('data-runtime')")
    status = c.js("document.getElementById('runtime-status').textContent")
    c.expect("오프라인: 실패를 화면에 밝힘", state == "failed" and "받지 못했다" in status, status)
    c.expect("오프라인: 실험대가 저장된 결과 보기로 안내", "저장된 결과 보기" in raw_text, raw_text)
    c.expect("오프라인: 저장된 결과 보기 그대로",
             c.js("document.querySelectorAll('#answer table tbody tr').length") > 0)
    return c


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--shots", type=Path, help="좁은 화면 갈무리를 둘 폴더")
    args = parser.parse_args(argv)
    read = lambda path: json.loads((FIXTURES / path).read_text(encoding="utf-8"))  # noqa: E731
    fixtures = {"maintenance": (read("demo_results.json"), read("planted.json")),
                "listing": (read("listing/demo_results.json"), read("listing/planted.json")),
                "opinion": read("second_opinion_results.json"),
                "opinion_jev": read("second_opinion_results_jev.json")}
    if args.shots:
        args.shots.mkdir(parents=True, exist_ok=True)
    print(f"페이지 크기: {PAGE_PATH.stat().st_size} 바이트")
    chrome = Chrome()
    try:
        checkers = [run_online(chrome, fixtures, args.shots), run_offline(chrome)]
    finally:
        chrome.close()
    passed = sum(len(c.passed) for c in checkers)
    failed = [f for c in checkers for f in c.failed]
    print(f"끝에서 끝 확인: 통과 {passed}, 실패 {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
