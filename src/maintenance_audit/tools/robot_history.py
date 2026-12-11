"""robot_history: 장비 한 대의 정비 이력(질의 01)."""

from typing import Any

from ..constants import EQUIPMENT_ID_RE, QUERY_EQUIPMENT_HISTORY
from ..db import run_query
from ._common import read_rows, require_pattern


def robot_history(equipment_id: str) -> dict[str, Any]:
    """장비 번호(R-000 꼴) 한 대의 정비 요청·정비 기록을 정정 기록을 반영해 시간 순서로 돌려준다."""

    def fetch(conn):
        checked = require_pattern("equipment_id", equipment_id, EQUIPMENT_ID_RE)
        return run_query(conn, QUERY_EQUIPMENT_HISTORY, {"equipment_id": checked})

    return read_rows(fetch)
