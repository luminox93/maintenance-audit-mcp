"""MCP 서버 조립만 한다. 실행: python -m maintenance_audit.server (stdio).

정비 도구 6개와 상품 정보 검수 도구 6개(이름 머리 listing_)를 한 서버가 낸다.
"""

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from .constants import SERVER_NAME
from .listing.tools import LISTING_TOOLS
from .tools import ALL_TOOLS

READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False,
                            idempotent_hint=True, open_world_hint=False)


def build_server():
    server = MCPServer(SERVER_NAME)
    for tool in ALL_TOOLS + LISTING_TOOLS:
        server.tool(annotations=READ_ONLY)(tool)
    return server


def main():
    build_server().run("stdio")


if __name__ == "__main__":
    main()
