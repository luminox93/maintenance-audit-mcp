"""listing_sheet_mismatch: 운영 시트 ↔ 등록 시스템 어긋남(질의 04)."""

from typing import Any

from ...constants import LISTING_MISMATCH_KINDS, QUERY_LISTING_SHEET_MISMATCH
from ...tools._common import require_choice
from ..db import run_listing_query
from ._common import read_listing_rows


def listing_sheet_mismatch(kind: str | None = None) -> dict[str, Any]:
    """운영 시트 행과 검수 요청이 어긋난 곳. kind로 한 종류만 고를 수 있다."""

    def fetch(conn):
        checked = require_choice("kind", kind, LISTING_MISMATCH_KINDS, allow_none=True)
        rows = run_listing_query(conn, QUERY_LISTING_SHEET_MISMATCH)
        return [row for row in rows if checked is None or row["kind"] == checked]

    return read_listing_rows(fetch)
