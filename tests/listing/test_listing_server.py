"""한 MCP 서버가 도구 12개를 낸다. 상품 정보 검수 도구 6개를 stdio로 부른 결과 = 같은 SQL 결과."""

import asyncio
import importlib.util
import json
from pathlib import Path

from mcp import Client

from maintenance_audit.constants import (DEMO_AS_OF, LISTING_DEMO_PRODUCT_ID,
                                         QUERY_DOCUMENT_STATUS, QUERY_LISTING_SHEET_MISMATCH,
                                         QUERY_PRODUCT_REVIEW_HISTORY, QUERY_REPEAT_REJECTION,
                                         QUERY_SUPPLEMENT_WAITING, REPEAT_REJECT_MIN_COUNT)
from maintenance_audit.db import run_sql
from maintenance_audit.listing.db import run_listing_query
from maintenance_audit.listing.results import build_listing_results
from maintenance_audit.listing.tools import LISTING_TOOL_NAMES
from maintenance_audit.server import build_server

REPO_ROOT = Path(__file__).resolve().parents[2]
DEMO_PATH = REPO_ROOT / "scripts" / "demo_client.py"
RESULTS_PATH = REPO_ROOT / "data" / "fixtures" / "listing" / "demo_results.json"


def load_demo_client():
    spec = importlib.util.spec_from_file_location("demo_client", DEMO_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def list_tools():
    async with Client(build_server()) as client:
        return (await client.list_tools()).tools


def test_server_lists_twelve_read_only_tools():
    tools = asyncio.run(list_tools())
    listing = {t.name for t in tools if t.name.startswith("listing_")}
    assert len(tools) == 12 and listing == set(LISTING_TOOL_NAMES) and len(listing) == 6
    assert all(t.annotations.read_only_hint and not t.annotations.destructive_hint for t in tools)


def expected_rows(conn):
    pending = [r["request_id"] for r in run_sql(
        conn, "SELECT request_id FROM v_pending_request ORDER BY requested_at, request_id")]
    return {
        "l1": run_listing_query(conn, QUERY_PRODUCT_REVIEW_HISTORY,
                                {"product_id": LISTING_DEMO_PRODUCT_ID}),
        "l2": run_listing_query(conn, QUERY_DOCUMENT_STATUS,
                                {"product_id": None, "as_of": DEMO_AS_OF, "state": "expired"}),
        "l3": pending,
        "l4": run_listing_query(conn, QUERY_REPEAT_REJECTION,
                                {"min_count": REPEAT_REJECT_MIN_COUNT}),
        "l5": run_listing_query(conn, QUERY_LISTING_SHEET_MISMATCH),
        "l6": run_listing_query(conn, QUERY_SUPPLEMENT_WAITING, {"as_of": DEMO_AS_OF}),
    }


def test_demo_client_over_stdio_matches_sql(generated, listing_generated, listing_conn):
    """하위 과정 서버에 MCP 프로토콜로 붙어 부른 결과가 같은 SQL 결과와 같다."""
    demo = load_demo_client()
    _names, results = asyncio.run(demo.call_all(generated["db"], listing_generated["db"]))
    listing = [r for r in results if r[0].startswith("l")]
    expected = expected_rows(listing_conn)
    assert [r[0] for r in listing] == list(expected)
    for question_id, _tool, _params, result in listing:
        rows = result["rows"]
        assert result["count"] == len(rows)
        if question_id == "l3":
            assert [r["request_id"] for r in rows] == expected["l3"]
        else:
            assert rows == expected[question_id], question_id


def test_committed_results_match_fresh_build(listing_generated, tmp_path):
    """자료·질의·파이프라인을 고치고 결과 요약을 다시 만들지 않으면 잡는다."""
    fresh = build_listing_results(listing_generated["db"], tmp_path)
    assert json.loads(RESULTS_PATH.read_text(encoding="utf-8")) == fresh
