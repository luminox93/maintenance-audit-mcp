"""recurrence_check: 같은 장비·같은 증상의 재발(질의 03)."""

from typing import Any

from ..constants import (QUERY_RECURRENCE, RECURRENCE_WINDOW_DAYS, RECURRENCE_WINDOW_MAX_DAYS,
                         RECURRENCE_WINDOW_MIN_DAYS)
from ..db import run_query
from ._common import read_rows, require_int_range


def recurrence_check(window_days: int = RECURRENCE_WINDOW_DAYS) -> dict[str, Any]:
    """앞 요청의 마지막 정비 뒤 window_days일(1~60) 안에 같은 장비·같은 증상 요청이 다시 열린 쌍."""

    def fetch(conn):
        checked = require_int_range("window_days", window_days,
                                    RECURRENCE_WINDOW_MIN_DAYS, RECURRENCE_WINDOW_MAX_DAYS)
        return run_query(conn, QUERY_RECURRENCE, {"window_days": checked})

    return read_rows(fetch)
