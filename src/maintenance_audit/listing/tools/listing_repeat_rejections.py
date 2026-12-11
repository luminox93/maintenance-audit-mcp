"""listing_repeat_rejections: 같은 공급사·같은 반려 사유 반복(질의 03)."""

from typing import Any

from ...constants import QUERY_REPEAT_REJECTION, REPEAT_REJECT_COUNT_RANGE, REPEAT_REJECT_MIN_COUNT
from ...tools._common import require_int_range
from ..db import run_listing_query
from ._common import read_listing_rows


def listing_repeat_rejections(min_count: int = REPEAT_REJECT_MIN_COUNT) -> dict[str, Any]:
    """정정을 반영한 반려 기록에서 같은 공급사·같은 사유가 min_count건(1~10) 이상인 묶음."""

    def fetch(conn):
        checked = require_int_range("min_count", min_count, *REPEAT_REJECT_COUNT_RANGE)
        return run_listing_query(conn, QUERY_REPEAT_REJECTION, {"min_count": checked})

    return read_listing_rows(fetch)
