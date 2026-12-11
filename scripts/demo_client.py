"""실제 MCP 클라이언트로 stdio 서버에 붙어 도구 12개를 차례로 부르고 표로 찍는다.

정비 도구 6개(q1~q6) 뒤에 상품 정보 검수 도구 6개(l1~l6)를 부른다.
실행: .venv/bin/python scripts/demo_client.py [정비 데이터베이스 경로] [상품 정보 검수 데이터베이스 경로]
서버는 python -m maintenance_audit.server 를 하위 과정으로 띄운다.
"""

import asyncio
import sys
from pathlib import Path

from mcp import Client
from mcp.client.stdio import StdioServerParameters

from maintenance_audit.constants import (DB_PATH_ENV, DEMO_AS_OF, LISTING_DB_PATH_ENV,
                                         RECURRENCE_WINDOW_DAYS)
from maintenance_audit.db import resolve_db_path
from maintenance_audit.listing.db import resolve_listing_db_path
from maintenance_audit.listing.results import QUESTIONS as LISTING_QUESTIONS

REPO_ROOT = Path(__file__).resolve().parents[1]
CELL_WIDTH = 20

# 결과 요약 질문 q1~q6과 같은 차례·같은 입력
DEMO_CALLS = (
    ("q1", "robot_history", {"equipment_id": "R-003"}),
    ("q2", "part_location", {"part_id": "P-007"}),
    ("q3", "open_issues", {}),
    ("q4", "recurrence_check", {"window_days": RECURRENCE_WINDOW_DAYS}),
    ("q5", "find_mismatch", {}),
    ("q6", "waiting_parts", {"as_of": DEMO_AS_OF}),
)
# 상품 정보 검수 결과 요약 질문 l1~l6과 같은 차례·같은 입력
LISTING_DEMO_CALLS = tuple((qid, tool.__name__, params)
                           for qid, _text, tool, params in LISTING_QUESTIONS)


def server_parameters(db_path, listing_db_path=None):
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "maintenance_audit.server"],
        env={DB_PATH_ENV: str(resolve_db_path(db_path)),
             LISTING_DB_PATH_ENV: str(resolve_listing_db_path(listing_db_path))},
        cwd=str(REPO_ROOT),
    )


async def call_all(db_path=None, listing_db_path=None):
    """도구 목록과 도구 12개 호출 결과를 돌려준다: (도구 이름 목록, [(질문, 도구, 입력, 결과)])."""
    results = []
    async with Client(server_parameters(db_path, listing_db_path)) as client:
        listed = await client.list_tools()
        for question_id, tool, params in DEMO_CALLS + LISTING_DEMO_CALLS:
            reply = await client.call_tool(tool, params)
            if reply.is_error:
                raise RuntimeError(f"{tool} 호출 실패: {reply.content}")
            results.append((question_id, tool, params, reply.structured_content))
    return [t.name for t in listed.tools], results


def cell(value):
    text = "" if value is None else str(value)
    return text if len(text) <= CELL_WIDTH else text[: CELL_WIDTH - 1] + "…"


def format_table(rows):
    if not rows:
        return ["(행 없음)"]
    columns = list(rows[0])
    lines = [" | ".join(f"{c:<{CELL_WIDTH}}" for c in columns)]
    lines.append("-+-".join("-" * CELL_WIDTH for _ in columns))
    lines += [" | ".join(f"{cell(row[c]):<{CELL_WIDTH}}" for c in columns) for row in rows]
    return lines


def render(tool_names, results):
    lines = [f"도구 {len(tool_names)}개: {', '.join(tool_names)}", ""]
    for question_id, tool, params, result in results:
        lines.append(f"[{question_id}] {tool}({params}) → {result['count']}행")
        lines += format_table(result["rows"])
        lines.append("")
    return "\n".join(lines)


def main():
    db_path = sys.argv[1] if len(sys.argv) > 1 else None
    listing_db_path = sys.argv[2] if len(sys.argv) > 2 else None
    tool_names, results = asyncio.run(call_all(db_path, listing_db_path))
    print(render(tool_names, results))


if __name__ == "__main__":
    main()
