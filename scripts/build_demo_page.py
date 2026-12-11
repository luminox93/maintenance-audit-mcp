"""데모 페이지 docs/index.html을 만든다.

사용: python scripts/build_demo_page.py
틀 docs/page/template.html에 CSS 조각, JS 조각, 두 분야의 결과 요약(demo_results.json),
실행 환경을 받기 전에 그릴 저장된 결과(page_examples.py가 같은 연결 모듈을 이 컴퓨터에서 돌린 값),
두 번째 판정기 실제 실행 결과, 대량 평가 요약·경계값별 표·종류별 표본,
브라우저 안 Python(Pyodide)이 실행할 저장소 파일을 그대로 넣는다.
`file://`로 열어도, 정적 호스팅에서도 돈다. 같은 입력이면 같은 결과가 나온다.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval_page_data import eval_page_data  # noqa: E402
from page_examples import page_examples  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
PAGE_DIR = REPO_ROOT / "docs" / "page"
TEMPLATE_PATH = PAGE_DIR / "template.html"
STYLE_PATHS = (PAGE_DIR / "style.css", PAGE_DIR / "lab.css")
# JS 조각은 이 차례로 이어 붙인다(뒤 조각이 앞 조각의 함수를 쓴다).
SCRIPT_PATHS = tuple(PAGE_DIR / "js" / name for name in (
    "dom.js", "domain_maintenance.js", "domain_listing.js", "domain.js", "runtime.js", "tabs.js",
    "close_mutate.js", "panel_close.js", "panel_ask.js", "panel_ledger.js", "panel_pipeline.js", "panel_sql.js",
    "eval_sweep.js", "eval_section.js", "second_opinion.js", "more.js", "main.js"))
RESULTS_PATH = REPO_ROOT / "data" / "fixtures" / "demo_results.json"
LISTING_RESULTS_PATH = REPO_ROOT / "data" / "fixtures" / "listing" / "demo_results.json"
SECOND_OPINION_PATH = REPO_ROOT / "data" / "fixtures" / "second_opinion_results.json"
SECOND_OPINION_JEV_PATH = REPO_ROOT / "data" / "fixtures" / "second_opinion_results_jev.json"
OUTPUT_PATH = REPO_ROOT / "docs" / "index.html"

# 페이지 안에 넣을 저장소 파일: 도구·파이프라인·생성기가 쓰는 꾸러미만 넣는다.
# server.py는 mcp를 import하므로 뺀다(브라우저에서 서버를 띄우지 않음).
# svg_bars.py는 그림 스크립트만 쓰므로 뺀다. export 꾸러미(Graph·Tableau)는 넣지 않는다.
PACKAGE_DIR = "src/maintenance_audit"
SUBPACKAGES = ("pipeline", "sample", "tools",
               "listing", "listing/pipeline", "listing/sample", "listing/tools")
EXCLUDED_FILES = ("src/maintenance_audit/server.py", "src/maintenance_audit/svg_bars.py")
SQL_FILES = ("sql/schema.sql", "sql/listing/schema.sql")
QUERY_DIRS = ("sql/queries", "sql/listing/queries")
FIXTURE_FILES = ("data/fixtures/source.json", "data/fixtures/maintenance_sheet.csv",
                 "data/fixtures/listing/source.json")
BRIDGE_DIR = "docs/page/py"

STYLE_MARK = "/*__STYLE__*/"
SCRIPT_MARK = "/*__SCRIPT__*/"
DATA_MARK = "__DEMO_DATA__"
LISTING_DATA_MARK = "__LISTING_DATA__"
OPINION_MARK = "__SECOND_OPINION_DATA__"
OPINION_JEV_MARK = "__SECOND_OPINION_JEV__"
FILES_MARK = "__REPO_FILES__"
EXAMPLES_MARK = "__PAGE_EXAMPLES__"
EVAL_MARK = "__EVAL_DATA__"


def embed_json(data, indent=1):
    """script 요소 안에 넣어도 닫는 꼬리표로 읽히지 않게 '</'를 바꾼다(JSON 값은 같음)."""
    text = json.dumps(data, ensure_ascii=False, indent=indent, sort_keys=False)
    return text.replace("</", "<\\/")


def replace_once(text, mark, value):
    if text.count(mark) != 1:
        raise ValueError(f"틀에 {mark} 자리가 정확히 하나여야 한다")
    return text.replace(mark, value)


def repo_file_paths():
    """넣을 파일의 저장소 기준 상대 경로(정렬)."""
    package = REPO_ROOT / PACKAGE_DIR
    found = list(package.glob("*.py"))
    for name in SUBPACKAGES:
        found += (package / name).glob("*.py")
    for query_dir in QUERY_DIRS:
        found += (REPO_ROOT / query_dir).glob("*.sql")
    found += (REPO_ROOT / BRIDGE_DIR).glob("*.py")
    relative = {p.relative_to(REPO_ROOT).as_posix() for p in found}
    relative |= set(SQL_FILES) | set(FIXTURE_FILES)
    return sorted(relative - set(EXCLUDED_FILES))


def repo_files():
    return {path: (REPO_ROOT / path).read_text(encoding="utf-8") for path in repo_file_paths()}


def _joined(paths):
    return "\n".join(p.read_text(encoding="utf-8").rstrip("\n") for p in paths)


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def jev_comparison(data):
    """유료 Jev 결과에서 7절 비교 한 줄에 쓸 값만 뽑는다(건별 값은 문서에 있다)."""
    return {"request_model": data["conditions"]["request_model"],
            "drafts": data["conditions"]["drafts"],
            "attempts": [{"id": a["id"], "agree_with_rule": a["summary"]["agree_with_rule"],
                          "disagree_with_rule": a["summary"]["disagree_with_rule"]}
                         for a in data["attempts"]]}


def build_page():
    page = TEMPLATE_PATH.read_text(encoding="utf-8")
    page = replace_once(page, STYLE_MARK, _joined(STYLE_PATHS))
    page = replace_once(page, SCRIPT_MARK, _joined(SCRIPT_PATHS))
    page = replace_once(page, DATA_MARK, embed_json(_read_json(RESULTS_PATH)))
    page = replace_once(page, LISTING_DATA_MARK, embed_json(_read_json(LISTING_RESULTS_PATH)))
    page = replace_once(page, OPINION_MARK, embed_json(_read_json(SECOND_OPINION_PATH), indent=None))
    page = replace_once(page, OPINION_JEV_MARK,
                        embed_json(jev_comparison(_read_json(SECOND_OPINION_JEV_PATH)), indent=None))
    page = replace_once(page, EVAL_MARK, embed_json(eval_page_data(), indent=None))
    page = replace_once(page, EXAMPLES_MARK, embed_json(page_examples(), indent=None))
    page = replace_once(page, FILES_MARK, embed_json(repo_files(), indent=None))
    return page


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv:
        print("인자를 받지 않는다", file=sys.stderr)
        return 2
    page = build_page()
    OUTPUT_PATH.write_text(page, encoding="utf-8")
    print(f"docs/index.html: {len(page.encode('utf-8'))} 바이트, 넣은 저장소 파일 {len(repo_file_paths())}개")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
