"""part_location: 부품의 지금 위치(질의 02)."""

from typing import Any

from ..constants import PART_ID_RE, QUERY_PART_LOCATION
from ..db import run_query
from ._common import read_rows, require_pattern


def part_location(part_id: str | None = None) -> dict[str, Any]:
    """부품 번호(P-000 꼴)의 가장 늦은 이동 기준 위치를 돌려준다. 비우면 모든 부품."""

    def fetch(conn):
        checked = require_pattern("part_id", part_id, PART_ID_RE, allow_none=True)
        return run_query(conn, QUERY_PART_LOCATION, {"part_id": checked})

    return read_rows(fetch)
