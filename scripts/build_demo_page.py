"""정적 데모 페이지 docs/index.html을 만든다.

사용: python scripts/build_demo_page.py
틀 docs/page/template.html에 docs/page/style.css, docs/page/app.js와
data/fixtures/demo_results.json을 그대로 넣어 바깥 자원 없는 한 파일을 만든다.
같은 입력이면 같은 결과가 나온다.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PAGE_DIR = REPO_ROOT / "docs" / "page"
TEMPLATE_PATH = PAGE_DIR / "template.html"
STYLE_PATH = PAGE_DIR / "style.css"
SCRIPT_PATH = PAGE_DIR / "app.js"
RESULTS_PATH = REPO_ROOT / "data" / "fixtures" / "demo_results.json"
OUTPUT_PATH = REPO_ROOT / "docs" / "index.html"

STYLE_MARK = "/*__STYLE__*/"
SCRIPT_MARK = "/*__SCRIPT__*/"
DATA_MARK = "__DEMO_DATA__"


def embed_json(data):
    """script 요소 안에 넣어도 닫는 꼬리표로 읽히지 않게 '</'를 바꾼다(JSON 값은 같음)."""
    text = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=False)
    return text.replace("</", "<\\/")


def replace_once(text, mark, value):
    if text.count(mark) != 1:
        raise ValueError(f"틀에 {mark} 자리가 정확히 하나여야 한다")
    return text.replace(mark, value)


def build_page(results=None):
    if results is None:
        results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    page = TEMPLATE_PATH.read_text(encoding="utf-8")
    page = replace_once(page, STYLE_MARK, STYLE_PATH.read_text(encoding="utf-8").rstrip("\n"))
    page = replace_once(page, SCRIPT_MARK, SCRIPT_PATH.read_text(encoding="utf-8").rstrip("\n"))
    page = replace_once(page, DATA_MARK, embed_json(results))
    return page


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv:
        print("인자를 받지 않는다", file=sys.stderr)
        return 2
    page = build_page()
    OUTPUT_PATH.write_text(page, encoding="utf-8")
    print(f"{OUTPUT_PATH}: {len(page.encode('utf-8'))} 바이트")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
