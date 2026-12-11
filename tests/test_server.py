"""MCP 서버(정비 분야): 정비 도구 6개·읽기 전용 표시, stdio 프로토콜로 부른 결과 = 같은 SQL 질의 결과.

상품 정보 검수 도구 6개는 tests/listing/test_listing_server.py가 본다.
"""

import asyncio
import importlib.util
from pathlib import Path

from mcp import Client

from maintenance_audit.constants import (DEMO_AS_OF, QUERY_EQUIPMENT_HISTORY, QUERY_PART_LOCATION,
                                         QUERY_RECURRENCE, QUERY_SHEET_MISMATCH,
                                         QUERY_WAITING_PARTS, RECURRENCE_WINDOW_DAYS)
from maintenance_audit.db import run_query, run_sql
from maintenance_audit.server import build_server

EXPECTED_TOOLS = {"robot_history", "part_location", "open_issues",
                  "recurrence_check", "find_mismatch", "waiting_parts"}
DEMO_PATH = Path(__file__).resolve().parents[1] / "scripts" / "demo_client.py"


def load_demo_client():
    spec = importlib.util.spec_from_file_location("demo_client", DEMO_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def list_tools():
    async with Client(build_server()) as client:
        return (await client.list_tools()).tools


def test_server_lists_six_read_only_maintenance_tools():
    tools = asyncio.run(list_tools())
    maintenance = [t for t in tools if not t.name.startswith("listing_")]
    assert {t.name for t in maintenance} == EXPECTED_TOOLS and len(maintenance) == 6
    assert all(t.annotations.read_only_hint and not t.annotations.destructive_hint for t in tools)


def expected_rows(conn):
    """도구를 거치지 않고 같은 SQL을 바로 돌린 결과(open_issues는 보기 v_open_request 기준)."""
    open_ids = [r["request_id"] for r in run_sql(
        conn, "SELECT request_id FROM v_open_request ORDER BY opened_at, request_id")]
    return {
        "q1": run_query(conn, QUERY_EQUIPMENT_HISTORY, {"equipment_id": "R-003"}),
        "q2": run_query(conn, QUERY_PART_LOCATION, {"part_id": "P-007"}),
        "q3": open_ids,
        "q4": run_query(conn, QUERY_RECURRENCE, {"window_days": RECURRENCE_WINDOW_DAYS}),
        "q5": run_query(conn, QUERY_SHEET_MISMATCH),
        "q6": run_query(conn, QUERY_WAITING_PARTS, {"as_of": DEMO_AS_OF}),
    }


def test_demo_client_over_stdio_matches_sql(generated, listing_generated, conn):
    """하위 과정 서버에 MCP 프로토콜로 붙어 부른 결과가 같은 SQL 결과와 같다."""
    demo = load_demo_client()
    tool_names, results = asyncio.run(demo.call_all(generated["db"], listing_generated["db"]))
    assert EXPECTED_TOOLS <= set(tool_names)
    expected = expected_rows(conn)
    results = [r for r in results if r[0].startswith("q")]
    for question_id, _tool, _params, result in results:
        rows = result["rows"]
        assert result["count"] == len(rows)
        if question_id == "q3":
            assert [r["request_id"] for r in rows] == expected["q3"]
        else:
            assert rows == expected[question_id], question_id
    assert len(results) == 6
