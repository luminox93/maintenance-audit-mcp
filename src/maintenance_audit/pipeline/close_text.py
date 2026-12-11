"""닫는 문구를 칸으로 나누고, 원자료에서 맞는 칸 값을 다시 읽어 견준다."""

from ..constants import (
    CLOSE_TEXT_FIELD_COUNT,
    CLOSE_TEXT_SEPARATOR,
    MALFORMED_CLOSE_TEXT,
    NO_PART_LABEL,
    WRONG_CLOSE_TEXT_KINDS,
)
from ..db import run_sql

# 정비 요청의 장비·증상과 마지막 정비 기록(정정 반영)의 조치·부품·날짜
_EXPECTED_SQL = """
SELECT r.equipment_id, r.symptom, e.action, e.part_id, substr(e.performed_at, 1, 10) AS performed_date
FROM maintenance_request AS r
JOIN v_effective_record AS e ON e.request_id = r.request_id
WHERE r.request_id = :request_id
ORDER BY e.performed_at DESC, e.record_id DESC
LIMIT 1
"""


def split_close_text(text):
    """다섯 칸으로 나눈다. 칸 수가 다르면 None."""
    fields = (text or "").split(CLOSE_TEXT_SEPARATOR)
    return fields if len(fields) == CLOSE_TEXT_FIELD_COUNT else None


def expected_fields(conn, request_id):
    """원자료에서 맞는 다섯 칸을 읽는다. 정비 기록이 없으면 None."""
    rows = run_sql(conn, _EXPECTED_SQL, {"request_id": request_id})
    if not rows:
        return None
    row = rows[0]
    return [row["equipment_id"], row["symptom"], row["action"],
            row["part_id"] or NO_PART_LABEL, row["performed_date"]]


def find_failures(conn, request_id, text):
    """틀린 칸마다 틀림 코드(wrong_*)를 돌려준다. 빈 목록이면 맞는 문구다."""
    actual = split_close_text(text)
    expected = expected_fields(conn, request_id)
    if actual is None or expected is None:
        return [MALFORMED_CLOSE_TEXT]
    return [kind for kind, got, want in zip(WRONG_CLOSE_TEXT_KINDS, actual, expected)
            if got != want]


def expected_state(conn, request_id):
    """두 번째 판정기에 넘길 원자료 객체."""
    expected = expected_fields(conn, request_id)
    if expected is None:
        return None
    keys = ("equipment_id", "symptom", "action", "part_id", "performed_date")
    return dict(zip(keys, expected))
