"""MCP 도구 6개. 모두 읽기 전용이다. 차례는 결과 요약 질문 q1~q6 차례와 같다."""

from .find_mismatch import find_mismatch
from .open_issues import open_issues
from .part_location import part_location
from .recurrence_check import recurrence_check
from .robot_history import robot_history
from .waiting_parts import waiting_parts

ALL_TOOLS = (robot_history, part_location, open_issues, recurrence_check, find_mismatch, waiting_parts)
TOOL_NAMES = tuple(tool.__name__ for tool in ALL_TOOLS)
