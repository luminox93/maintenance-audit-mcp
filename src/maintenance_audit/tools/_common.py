"""도구 6개가 함께 쓰는 연결·출력 꼴·입력 검사."""

import re
from datetime import date

from ..constants import DATE_RE, INVALID_INPUT_ERROR
from ..db import connect_readonly


class InvalidInput(ValueError):
    """입력 꼴이 틀렸다. detail 글이 그대로 오류 응답에 들어간다."""


def rows_result(rows):
    """출력 공통 꼴: {"count": 행 수, "rows": 행 목록}."""
    return {"count": len(rows), "rows": rows}


def error_result(detail):
    return {"error": INVALID_INPUT_ERROR, "detail": detail}


def read_rows(fetch, db_path=None):
    """읽기 전용 연결을 열어 fetch(conn)을 돌리고 닫는다. 입력 오류는 오류 꼴로 바꾼다.

    db_path가 없으면 정비 자료 경로(환경 변수 → 기본 경로)를 쓴다.
    """
    try:
        conn = connect_readonly(db_path)
    except FileNotFoundError as exc:
        raise RuntimeError(str(exc)) from exc
    try:
        return rows_result(fetch(conn))
    except InvalidInput as exc:
        return error_result(str(exc))
    finally:
        conn.close()


def require_pattern(name, value, pattern, allow_none=False):
    """value가 정규식 pattern에 맞는지 본다. allow_none이면 None도 받는다."""
    if value is None and allow_none:
        return None
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise InvalidInput(f"{name} 꼴이 틀렸다: {value!r} (꼴 {pattern})")
    return value


def require_int_range(name, value, low, high):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise InvalidInput(f"{name}는 {low}~{high} 사이 정수여야 한다: {value!r}")
    return value


def require_choice(name, value, choices, allow_none=False):
    if value is None and allow_none:
        return None
    if value not in choices:
        raise InvalidInput(f"{name}는 {', '.join(choices)} 가운데 하나여야 한다: {value!r}")
    return value


def require_date(name, value):
    """YYYY-MM-DD 꼴이고 실제로 있는 날짜인지 본다."""
    require_pattern(name, value, DATE_RE)
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise InvalidInput(f"{name}가 없는 날짜다: {value!r}") from exc
    return value
