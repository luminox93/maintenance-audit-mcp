"""정적 데모 페이지: 안에 넣은 JSON이 결과 요약과 같고, 바깥 주소가 없다."""

import importlib.util
import json
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
PAGE_PATH = REPO_ROOT / "docs" / "index.html"
RESULTS_PATH = REPO_ROOT / "data" / "fixtures" / "demo_results.json"
DATA_BLOCK = re.compile(r'<script id="demo-data" type="application/json">(.*?)</script>', re.S)


def _load_builder():
    spec = importlib.util.spec_from_file_location(
        "build_demo_page", REPO_ROOT / "scripts" / "build_demo_page.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def page():
    return PAGE_PATH.read_text(encoding="utf-8")


def test_embedded_json_equals_demo_results(page):
    blocks = DATA_BLOCK.findall(page)
    assert len(blocks) == 1
    expected = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    assert json.loads(blocks[0]) == expected


def test_page_has_no_external_address(page):
    assert "http://" not in page
    assert "https://" not in page


def test_committed_page_matches_fresh_build(page):
    # 틀·조각·결과 요약을 고치고 페이지를 다시 만들지 않으면 잡는다
    assert _load_builder().build_page() == page


def test_embed_json_cannot_close_script_element():
    text = _load_builder().embed_json({"note": "</script><b>"})
    assert "</" not in text
    assert json.loads(text) == {"note": "</script><b>"}
