"""데모 페이지 화면 녹화: 헤드리스 크롬으로 docs/index.html을 실제로 조작하며 낱장을 찍고 GIF로 잇는다.

사용: python scripts/record_demo.py [--out docs/media/demo.gif] [--keep-frames 폴더]
차례: 첫 화면(저장된 결과 → 실행 준비) → 문구 글자를 고쳐 걸림 → 바꿔 보기·되돌리기 → 질문 인자 바꾸기
→ 장부 칸 고쳐 어긋남 찾기 → 파이프라인 검사 넣음·없음 → 평가 경계값 → 상품 정보 검수로 바꿔 문구 검사.
낱장은 페이지 영역만 찍는다(주소 표시줄 없음). ffmpeg와 인터넷(고정한 Pyodide 주소)이 필요하다.
"""

import argparse
import base64
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdp_pipe import Chrome  # noqa: E402
from check_demo_page import HELPERS, PAGE_PATH, wait_attribute, Checker  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = REPO_ROOT / "docs" / "media" / "demo.gif"
WIDTH, HEIGHT = 1100, 700
GIF_FPS = 10
GIF_COLORS = 128
BOOT_TIMEOUT = 240


class Recorder:
    def __init__(self, chrome, session, frame_dir):
        self.chrome, self.session, self.frame_dir = chrome, session, frame_dir
        self.c = Checker(chrome, session)
        self.frames = []  # (파일, 보이는 초)

    def shot(self, seconds):
        data = self.chrome.send("Page.captureScreenshot", {"format": "png"}, self.session)["data"]
        path = self.frame_dir / f"{len(self.frames):04d}.png"
        path.write_bytes(base64.b64decode(data))
        self.frames.append((path, seconds))

    def js(self, expression):
        return self.c.js(expression)

    def act(self, steps, box, seconds):
        self.c.act(steps, box)
        self.shot(seconds)

    def tab(self, name, seconds=0.6):
        self.js(f"window.scrollTo(0, 0); Demo.selectTab({name!r}, true); true")
        self.shot(seconds)

    def type_into(self, selector, text, box, per_frame=0.1, start=0):
        """text[:start] 뒤로 글자를 한 자씩 넣으며 낱장을 찍고(사람이 치는 모습), 결과 칸의 새 실행을 기다린다."""
        before = self.js(f"window.__check.run({box!r})") if box else None
        for end in range(start, len(text) + 1):
            self.js(f"(function () {{ var n = document.querySelector({selector!r}); n.value = {text[:end]!r};"
                    "n.dispatchEvent(new Event('input', { bubbles: true })); return true; })()")
            self.shot(per_frame)
        if box:
            self.js(f"window.__check.waitAfter({box!r}, {before!r})")


def record_close(r):
    r.shot(1.6)  # 저장된 결과로 그린 첫 화면
    wait_attribute(r.c, "data-runtime", ("ready",), BOOT_TIMEOUT)
    r.js("window.__check.waitAfter('#close-result', '__none__')")
    r.shot(1.2)
    text = r.js("document.getElementById('close-text').value")
    cut = text.rindex("-") + 1  # 정비 날짜의 날 두 자리를 지우고 다른 날을 친다
    for end in (len(text) - 1, cut):  # 날 두 자리를 한 자씩 지운다
        r.js(f"window.__check.set('#close-text', {text[:end]!r}); true")
        r.shot(0.25)
    r.type_into("#close-text", text[:cut] + "28", "#close-result", per_frame=0.3, start=cut + 1)
    r.shot(2.4)
    r.act([("click", '#close-mutations [data-mutation="undo"]')], "#close-result", 1.0)
    r.act([("click", '#close-mutations [data-mutation="part"]')], "#close-result", 2.0)
    r.act([("click", '#close-mutations [data-mutation="undo"]')], "#close-result", 1.0)


def record_ask(r):
    r.tab("ask", 1.2)
    r.act([("click", '#ask-pills [data-question="q4"]')], "#ask-result", 1.4)
    r.type_into("#ask-param-window_days", "30", None, per_frame=0.25)
    r.act([("click", "#ask-run")], "#ask-result", 2.4)


def record_ledger(r):
    r.tab("ledger", 1.4)
    r.js("window.__check.set('#ledger-row', '12'); true")
    r.shot(0.8)
    r.type_into("#ledger-field-equipment_id", "R-001", None, per_frame=0.2)
    r.act([("click", "#ledger-save")], "#ledger-result", 2.6)
    r.act([("click", "#ledger-immutable")], "#ledger-result", 2.0)
    r.act([("click", "#ledger-reset")], "#ledger-result", 0.6)


def record_pipeline(r):
    r.tab("pipeline", 1.0)
    r.act([("click", "#pipeline-checked")], "#pipeline-result", 2.0)
    r.act([("click", "#pipeline-unchecked")], "#pipeline-result", 1.4)
    r.js("window.__check.click('#pipeline-result [data-case=\"T-0024\"]'); true")
    r.shot(2.4)


def record_eval(r):
    r.tab("eval", 1.4)
    for value in ("0.4", "0.3", "0.2", "0.7", "0.8"):
        r.js(f"(function () {{ var n = document.getElementById('sweep-threshold'); n.value = {value!r};"
             "n.dispatchEvent(new Event('input')); return true; })()")
        r.shot(0.7)
    r.shot(1.2)


def record_listing(r):
    r.tab("close", 0.4)
    before = r.js("window.__check.run('#close-result')")
    r.js("window.__check.click('#domain-listing'); true")
    r.js(f"window.__check.waitAfter('#close-result', {before!r})")
    r.shot(1.6)
    r.act([("click", '#close-mutations [data-mutation="document"]')], "#close-result", 2.4)


def make_gif(frames, out, work):
    """낱장마다 보이는 시간을 적은 목록으로 ffmpeg 팔레트 GIF를 만든다."""
    listing = work / "frames.txt"
    lines = []
    for path, seconds in frames:
        lines += [f"file '{path.name}'", f"duration {seconds:.2f}"]
    lines.append(f"file '{frames[-1][0].name}'")  # 마지막 낱장 시간을 지키려면 한 번 더 적는다
    listing.write_text("\n".join(lines) + "\n", encoding="utf-8")
    graph = (f"fps={GIF_FPS},scale={WIDTH}:-1:flags=lanczos,split[a][b];"
             f"[a]palettegen=max_colors={GIF_COLORS}:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing.name,
                    "-vf", graph, "-t", f"{sum(seconds for _, seconds in frames):.2f}",
                    "-loop", "0", str(out.resolve())], cwd=work, check=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--keep-frames", type=Path, help="낱장을 남길 폴더")
    args = parser.parse_args(argv)
    if not shutil.which("ffmpeg"):
        print("ffmpeg가 필요하다", file=sys.stderr)
        return 2
    work = Path(tempfile.mkdtemp(prefix="record-demo-"))
    chrome = Chrome()
    try:
        session = chrome.open_page("about:blank")
        chrome.send("Emulation.setDeviceMetricsOverride", {"width": WIDTH, "height": HEIGHT,
                    "deviceScaleFactor": 1, "mobile": False}, session)
        chrome.send("Emulation.setEmulatedMedia", {"features": [
            {"name": "prefers-color-scheme", "value": "light"}]}, session)
        chrome.send("Page.navigate", {"url": PAGE_PATH.as_uri()}, session)
        r = Recorder(chrome, session, work)
        wait_attribute(r.c, "data-ready", ("yes",), 30)
        r.js(HELPERS)
        for step in (record_close, record_ask, record_ledger, record_pipeline, record_eval, record_listing):
            step(r)
        errors = chrome.errors(session)
    finally:
        chrome.close()
    if errors:
        print("콘솔 오류:", "; ".join(errors), file=sys.stderr)
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    make_gif(r.frames, args.out, work)
    total = sum(seconds for _, seconds in r.frames)
    print(f"{args.out.name}: 낱장 {len(r.frames)}장, 길이 {total:.1f}초, {args.out.stat().st_size} 바이트")
    if args.keep_frames:
        shutil.copytree(work, args.keep_frames, dirs_exist_ok=True)
    shutil.rmtree(work)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
