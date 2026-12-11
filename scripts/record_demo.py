"""데모 페이지 화면 녹화: 헤드리스 크롬으로 docs/index.html을 실제로 조작하며 낱장을 찍고 GIF로 잇는다.

사용: python scripts/record_demo.py [--out docs/media/demo.gif] [--keep-frames 폴더]
차례: 실행 환경 켜기 → 도구 입력 바꿔 실행 → 틀린 입력 오류 → 검사기에서 한 칸 고쳐 걸림·통과
→ 파이프라인 실행 → 평가 절 표와 표본 보기 → 상품 정보 검수로 바꿔 파이프라인 한 번.
낱장은 페이지 영역만 찍는다(주소 표시줄 없음). ffmpeg와 인터넷(고정한 Pyodide 주소)이 필요하다.
"""

import argparse
import base64
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdp_pipe import Chrome  # noqa: E402
from check_demo_page import HELPERS, PAGE_PATH, wait_attribute, Checker  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = REPO_ROOT / "docs" / "media" / "demo.gif"
WIDTH, HEIGHT = 960, 600
TOP_GAP = 56  # 위에 붙는 분야 막대 높이만큼 띄운다
GIF_FPS = 10
GIF_COLORS = 128
BOOT_TIMEOUT = 240
BOOT_FRAMES = 5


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

    def scroll_to(self, selector, gap=TOP_GAP):
        self.js(f"window.scrollTo(0, document.querySelector({selector!r}).getBoundingClientRect().top"
                f" + window.scrollY - {gap}); true")
        time.sleep(0.15)

    def act(self, steps, box):
        return self.c.act(steps, box)

    def type_into(self, selector, text, per_frame=0.12):
        """글자를 몇 자씩 넣으며 낱장을 찍는다(사람이 치는 모습)."""
        for end in range(1, len(text) + 1):
            self.js(f"window.__check.set({selector!r}, {text[:end]!r}); true")
            self.shot(per_frame)

    def focus_click(self, selector, seconds=0.4):
        self.js(f"document.querySelector({selector!r}).focus(); true")
        self.shot(seconds)


def record_boot(r):
    r.shot(2.0)
    r.scroll_to("#runtime", gap=16)
    r.focus_click("#runtime-start")
    r.js("window.__check.click('#runtime-start'); true")
    # 받는 동안은 낱장을 BOOT_FRAMES장까지만 찍는다(망 속도와 녹화 길이를 떼어 놓는다)
    for _ in range(BOOT_FRAMES):
        if r.js("document.documentElement.getAttribute('data-runtime')") != "loading":
            break
        r.shot(0.3)
        time.sleep(0.25)
    wait_attribute(r.c, "data-runtime", ("ready",), BOOT_TIMEOUT)
    r.shot(1.5)


def record_tool(r):
    r.scroll_to("#tool-lab")
    r.js("window.__check.set('#tool-select', 'robot_history'); true")
    r.shot(0.6)
    r.js("window.__check.set('#tool-param-equipment_id', ''); true")
    r.type_into("#tool-param-equipment_id", "R-007")
    r.focus_click("#tool-run")
    r.act([("click", "#tool-run")], "#tool-result")
    r.scroll_to("#tool-result", gap=TOP_GAP + 120)
    r.shot(2.2)
    r.scroll_to("#tool-wrong-examples", gap=TOP_GAP + 40)
    r.act([("click", '#tool-wrong-examples [data-example="wrong-1"]')], "#tool-result")
    r.shot(2.2)


def record_close(r):
    r.scroll_to("#close-lab")
    # 초안 불러오기는 원본 JSON 칸을 만들지 않으므로 상태만 기다린다
    r.js("window.__check.set('#close-draft', 'T-0024'); window.__check.wait('#close-result')")
    r.shot(0.8)
    r.act([("click", "#close-run")], "#close-result")
    r.scroll_to("#close-fields", gap=TOP_GAP + 10)
    r.shot(2.0)
    # 칸별 결과 표 다섯째 줄(정비 날짜)의 "원자료로 만든 값"을 읽어 그 칸만 고친다
    right = r.js("document.querySelectorAll('#close-result tbody tr')[4].children[3].textContent")
    r.js("window.__check.set('#close-field-4', ''); true")
    r.type_into("#close-field-4", right, per_frame=0.08)
    r.act([("click", "#close-run")], "#close-result")
    r.shot(2.2)


def record_pipeline(r):
    r.scroll_to("#pipeline-run", gap=TOP_GAP + 40)
    r.focus_click("#pipeline-run")
    r.act([("click", "#pipeline-run")], "#pipeline-live")
    r.scroll_to("#pipeline-live", gap=TOP_GAP + 10)
    r.shot(2.5)


def record_eval(r):
    r.scroll_to("#evaluation")
    r.shot(2.5)
    r.scroll_to("#eval-judges", gap=TOP_GAP + 40)
    r.shot(2.2)
    r.scroll_to("#eval-kind", gap=TOP_GAP + 40)
    r.focus_click("#eval-kind", seconds=0.6)
    r.js("window.__check.set('#eval-kind', 'recurrence_missed_paraphrase'); true")
    r.shot(3.0)


def record_listing(r):
    r.scroll_to("#domain")
    r.shot(0.6)
    r.js("window.__check.click('#domain-listing'); true")
    r.shot(1.4)
    r.scroll_to("#pipeline-run", gap=TOP_GAP + 40)
    r.act([("click", "#pipeline-run")], "#pipeline-live")
    r.scroll_to("#pipeline-live", gap=TOP_GAP + 10)
    r.shot(3.0)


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
        for step in (record_boot, record_tool, record_close, record_pipeline, record_eval, record_listing):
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
