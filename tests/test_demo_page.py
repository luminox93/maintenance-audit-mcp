"""데모 페이지: 안에 넣은 결과 요약·저장소 파일이 저장소와 같고, 바깥 주소는 고정한 Pyodide 하나다."""

import importlib.util
import json
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
PAGE_PATH = REPO_ROOT / "docs" / "index.html"
RESULTS_PATH = REPO_ROOT / "data" / "fixtures" / "demo_results.json"
PYODIDE_BASE = re.compile(r"https://cdn\.jsdelivr\.net/pyodide/v\d+\.\d+\.\d+/full/")


def _script_block(page, block_id):
    pattern = re.compile(rf'<script id="{block_id}" type="application/json">(.*?)</script>', re.S)
    blocks = pattern.findall(page)
    assert len(blocks) == 1
    return json.loads(blocks[0])


def _load_script(name):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def page():
    return PAGE_PATH.read_text(encoding="utf-8")


def test_embedded_json_equals_demo_results(page):
    expected = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    assert _script_block(page, "demo-data") == expected


def test_only_external_address_is_pinned_pyodide(page):
    # 판 번호 없는 주소(latest 등)나 다른 바깥 자원이 끼면 잡는다
    addresses = set(re.findall(r"https?://[^\s\"'<>)]+", page))
    assert len(addresses) == 1
    assert PYODIDE_BASE.fullmatch(addresses.pop())


def test_embedded_repo_files_equal_repository(page):
    files = _script_block(page, "repo-files")
    assert {"src/maintenance_audit/pipeline/close_text.py", "sql/schema.sql",
            "data/fixtures/source.json", "docs/page/py/demo_runtime.py"} <= set(files)
    assert "src/maintenance_audit/server.py" not in files
    for path, text in files.items():
        assert (REPO_ROOT / path).read_text(encoding="utf-8") == text, path
        assert not re.search(r"^\s*(from|import) mcp\b", text, re.M), path


def test_committed_page_matches_fresh_build(page):
    # 틀·조각·결과 요약·넣은 저장소 파일을 고치고 페이지를 다시 만들지 않으면 잡는다
    assert _load_script("build_demo_page").build_page() == page


def test_embed_json_cannot_close_script_element():
    text = _load_script("build_demo_page").embed_json({"note": "</script><b>"})
    assert "</" not in text
    assert json.loads(text) == {"note": "</script><b>"}


@pytest.mark.browser
def test_page_runs_repository_code_in_headless_chrome():
    # 헤드리스 크롬과 인터넷(Pyodide)이 필요하다: pytest -m browser
    assert _load_script("check_demo_page").main([]) == 0
