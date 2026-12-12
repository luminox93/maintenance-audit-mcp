"""데모 페이지 끝에서 끝 확인: 헤드리스 크롬으로 docs/index.html을 열어 여섯 탭에서 값을 실제로 바꿔 본다.

사용: python scripts/check_demo_page.py [--shots 폴더]
확인: 첫 화면(1440×900, 360×800)에 문구 입력 칸·바꿔 보기 단추·검사 결과가 화면 안에 보임,
실행 환경이 저절로 켜짐, 두 분야에서 문구 검사·질문하기·장부 값 바꾸기·파이프라인·SQL의 결과가
같은 입력을 이 컴퓨터의 Python으로 직접 돌린 값과 같음(check_demo_tabs.py, check_demo_run.py),
평가 탭 경계값과 표(check_demo_eval.py), 두 번째 판정기(check_demo_more.py), 콘솔 오류 0,
오프라인일 때 저장된 결과 보기로 내려감. 인터넷(고정한 Pyodide 주소)이 필요하다.
--shots를 주면 첫 화면 두 크기의 갈무리를 그 폴더에 둔다.
"""

import argparse
import base64
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdp_pipe import Chrome, CdpError  # noqa: E402
from check_demo_eval import check_eval, check_sweep  # noqa: E402
from check_demo_more import check_second_opinion  # noqa: E402
from check_demo_run import check_pipeline, check_sql  # noqa: E402
from check_demo_tabs import check_ask, check_close, check_ledger  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
PAGE_PATH = REPO_ROOT / "docs" / "index.html"
FIXTURES = REPO_ROOT / "data" / "fixtures"
VIEWPORTS = ((1440, 900, False), (360, 800, True))
# 첫 화면 안에 들어와야 하는 요소: 문구 입력 칸, 첫 바꿔 보기 단추, 검사 결과 줄
FIRST_SCREEN = ("#close-text", "#close-mutations button", "#close-result .verdict")

# 페이지 안에서 쓰는 작은 조작 도구. 결과 칸의 data-run이 바뀌고 data-state가 done이 될 때까지 기다린다.
HELPERS = r"""
window.__check = {
  run: function (sel) { return document.querySelector(sel).getAttribute("data-run"); },
  waitAfter: function (sel, before, ms) {
    return new Promise(function (resolve, reject) {
      var start = Date.now();
      (function poll() {
        var box = document.querySelector(sel);
        if (box.getAttribute("data-run") !== before && box.getAttribute("data-state") === "done") return resolve(true);
        if (Date.now() - start > (ms || 200000)) return reject(new Error("시간 초과: " + sel));
        setTimeout(poll, 30);
      })();
    });
  },
  waitLive: function (sel, ms) {
    return new Promise(function (resolve, reject) {
      var start = Date.now();
      (function poll() {
        var box = document.querySelector(sel);
        if (box.getAttribute("data-source") === "live" && box.getAttribute("data-state") === "done") return resolve(true);
        if (Date.now() - start > (ms || 30000)) return reject(new Error("실제 실행으로 바뀌지 않음: " + sel));
        setTimeout(poll, 30);
      })();
    });
  },
  raw: function (sel) {
    var node = document.querySelector(sel + " [data-raw]");
    return node ? JSON.parse(node.textContent) : { text: document.querySelector(sel).textContent };
  },
  click: function (sel) { document.querySelector(sel).click(); },
  set: function (sel, value) {
    var node = document.querySelector(sel);
    node.value = value;
    node.dispatchEvent(new Event("input", { bubbles: true }));
    node.dispatchEvent(new Event("change", { bubbles: true }));
  },
  act: async function (steps, box) {
    var before = this.run(box);
    for (var i = 0; i < steps.length; i++) {
      var s = steps[i];
      if (s[0] === "click") this.click(s[1]); else this.set(s[1], s[2]);
    }
    await this.waitAfter(box, before);
    return this.raw(box);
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
        """steps: [("click", 선택자)] 또는 [("set", 선택자, 값)]. 결과 칸의 새 실행이 끝나길 기다린다."""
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
        time.sleep(0.1)
    raise CdpError(f"{name}가 {values} 가운데 하나가 되지 않았다")


def open_sized(chrome, width, height, mobile, block=False):
    session = chrome.open_page("about:blank")
    chrome.send("Emulation.setDeviceMetricsOverride", {"width": width, "height": height,
                "deviceScaleFactor": 1, "mobile": mobile}, session)
    if block:
        chrome.send("Network.setBlockedURLs", {"urls": ["*cdn.jsdelivr.net*"]}, session)
    chrome.send("Page.navigate", {"url": PAGE_PATH.as_uri()}, session)
    c = Checker(chrome, session)
    wait_attribute(c, "data-ready", ("yes",), 30)
    c.js(HELPERS)
    return c


def check_first_screen(chrome, width, height, mobile, shots):
    """열자마자(실행 환경을 받기 전에도) 입력 칸·단추·결과가 스크롤 없이 화면 안에 있는가."""
    c = open_sized(chrome, width, height, mobile)
    boxes = c.js("[" + ",".join(f"document.querySelector({json.dumps(s)}).getBoundingClientRect().toJSON()"
                                for s in FIRST_SCREEN) + "]")
    inside = all(b["top"] >= 0 and b["bottom"] <= height and b["right"] <= width and b["height"] > 0 for b in boxes)
    c.expect(f"첫 화면 {width}×{height}: 입력 칸·바꿔 보기·검사 결과가 화면 안",
             inside, json.dumps([(round(b["top"]), round(b["bottom"])) for b in boxes]))
    c.expect(f"첫 화면 {width}×{height}: 가로 넘침 없음",
             c.js("document.documentElement.scrollWidth") <= width, str(c.js("document.documentElement.scrollWidth")))
    state = wait_attribute(c, "data-runtime", ("ready", "failed"))
    c.expect(f"첫 화면 {width}×{height}: 실행 환경이 단추 없이 켜짐", state == "ready",
             c.js("document.getElementById('runtime-status').textContent"))
    c.js("window.__check.waitAfter('#close-result', '__none__')")
    c.expect(f"첫 화면 {width}×{height}: 켜진 뒤 실제 실행 결과로 바뀜",
             c.js("document.getElementById('close-result').getAttribute('data-source')") == "live")
    if mobile:
        check_tab_strip_keys(c, width)
    if shots:
        shot = chrome.send("Page.captureScreenshot", {"format": "png"}, c.session)
        (shots / f"first-{width}x{height}.png").write_bytes(base64.b64decode(shot["data"]))
    return c


def check_tab_strip_keys(c, width):
    """좁은 화면에서 방향키로 탭을 옮기면 고른 탭이 탭 줄 안에 다 보이게 탭 줄이 밀린다(검사 7차 5-1)."""
    names = c.js("Array.from(document.querySelectorAll('[role=tab]')).map(t => t.dataset.tab)")
    hidden = []
    for at in range(1, len(names)):
        c.js(f"document.querySelector('[data-tab={names[at - 1]}]').dispatchEvent("
             "new KeyboardEvent('keydown', {key: 'ArrowRight', bubbles: true})); true")
        time.sleep(0.5)  # 탭 줄은 부드럽게 밀린다
        inside = c.js(f"(function () {{ var s = document.querySelector('.tabs').getBoundingClientRect();"
                      f"var t = document.querySelector('[data-tab={names[at]}]').getBoundingClientRect();"
                      "return t.left >= s.left - 1 && t.right <= s.right + 1; })()")
        if not inside:
            hidden.append(names[at])
    c.expect(f"첫 화면 {width}폭: 방향키로 고른 탭이 탭 줄 안에 다 보임", not hidden, str(hidden))
    c.js("Demo.selectTab('close', false); true")


def run_online(chrome, fixtures):
    c = open_sized(chrome, 1440, 900, False)
    started = time.monotonic()
    state = wait_attribute(c, "data-runtime", ("ready", "failed"))
    measured = c.js("document.documentElement.getAttribute('data-runtime-seconds')")
    print(f"실행 준비까지: 바깥에서 잰 값 {time.monotonic() - started:.1f}초, 페이지가 잰 값 {measured}초")
    c.expect("실행 환경 준비", state == "ready", c.js("document.getElementById('runtime-status').textContent"))
    if state == "ready":
        for domain in ("maintenance", "listing"):
            results, planted, wrong, holds = fixtures[domain]
            c.js(f"window.__check.click('#domain-{domain}'); true")
            c.expect(f"분야 {domain}", c.js("document.documentElement.getAttribute('data-domain')") == domain)
            check_close(c, domain, wrong)
            check_ask(c, domain, results)
            check_ledger(c, domain, results)
            check_pipeline(c, domain, results, wrong, holds)
            check_sql(c, domain)
    check_sweep(c)
    check_eval(c)
    check_second_opinion(c, fixtures["opinion"], fixtures["opinion_jev"])
    errors = chrome.errors(c.session)
    c.expect("콘솔 오류 0", not errors, "; ".join(errors))
    return c


def run_offline(chrome):
    """Pyodide 주소를 막고 열면 실패를 밝히고, 저장된 결과는 그대로, 고친 문구는 돌리지 못함을 밝힌다."""
    c = open_sized(chrome, 1440, 900, False, block=True)
    state = wait_attribute(c, "data-runtime", ("ready", "failed"), 60)
    status = c.js("document.getElementById('runtime-status').textContent")
    c.expect("오프라인: 실패를 화면에 밝힘", state == "failed" and "받지 못했다" in status, status)
    c.expect("오프라인: 첫 화면 문구 검사는 저장된 결과", c.js(
        "document.getElementById('close-result').getAttribute('data-source')") == "stored")
    text = c.act([("click", '#close-mutations [data-mutation]')], "#close-result").get("text", "")
    c.expect("오프라인: 고친 문구는 돌리지 못함을 밝힘", "실행 환경이 없어" in text, text)
    c.js("Demo.selectTab('ask'); true")
    c.expect("오프라인: 질문하기 저장된 결과 표", c.js("document.querySelectorAll('#ask-result tbody tr').length") > 0)
    return c


def _fixtures():
    read = lambda path: json.loads((FIXTURES / path).read_text(encoding="utf-8"))  # noqa: E731
    planted, listing = read("planted.json"), read("listing/planted.json")
    return {
        "maintenance": (read("demo_results.json"), planted,
                        {w["request_id"]: [w["kind"]] for w in planted["wrong_close_texts"]},
                        {h["request_id"]: h["reason"] for h in planted["judge_holds"]}),
        "listing": (read("listing/demo_results.json"), listing,
                    {w["request_id"]: w["failures"] for w in listing["wrong_decisions"]},
                    {h["request_id"]: h["reason"] for h in listing["judge_holds"]}),
        "opinion": read("second_opinion_results.json"),
        "opinion_jev": read("second_opinion_results_jev.json"),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--shots", type=Path, help="첫 화면 갈무리를 둘 폴더")
    args = parser.parse_args(argv)
    if args.shots:
        args.shots.mkdir(parents=True, exist_ok=True)
    print(f"페이지 크기: {PAGE_PATH.stat().st_size} 바이트")
    chrome = Chrome()
    try:
        checkers = [check_first_screen(chrome, w, h, m, args.shots) for w, h, m in VIEWPORTS]
        checkers += [run_online(chrome, _fixtures()), run_offline(chrome)]
    finally:
        chrome.close()
    passed = sum(len(c.passed) for c in checkers)
    failed = [f for c in checkers for f in c.failed]
    print(f"끝에서 끝 확인: 통과 {passed}, 실패 {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
