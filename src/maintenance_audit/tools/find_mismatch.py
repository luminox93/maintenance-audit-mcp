"""find_mismatch: 정비 시트 행과 정비 요청의 어긋남(질의 04)."""

from typing import Any

from ..constants import MISMATCH_KINDS, QUERY_SHEET_MISMATCH
from ..db import run_query
from ._common import read_rows, require_choice


def find_mismatch(kind: str | None = None) -> dict[str, Any]:
    """어긋남 4종(missing_in_sheet, unknown_request, equipment_mismatch, status_mismatch). kind로 한 종만 고를 수 있다."""

    def fetch(conn):
        checked = require_choice("kind", kind, MISMATCH_KINDS, allow_none=True)
        rows = run_query(conn, QUERY_SHEET_MISMATCH)
        return [row for row in rows if checked is None or row["kind"] == checked]

    return read_rows(fetch)
