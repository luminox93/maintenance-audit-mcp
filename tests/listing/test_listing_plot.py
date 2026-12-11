"""반려 사유 그림: 저장소에 올린 SVG가 질의 03 결과로 새로 그린 것과 같은지."""

import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "plot_listing_reject_reasons.py"


def _load():
    spec = importlib.util.spec_from_file_location("plot_listing_reject_reasons", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_committed_svg_matches_fresh_render(listing_generated):
    plot = _load()
    svg = plot.render_svg(plot.reject_rows(listing_generated["db"]))
    assert plot.OUTPUT_PATH.read_text(encoding="utf-8") == svg
    assert "V-05 금지 표현 3건" in svg
