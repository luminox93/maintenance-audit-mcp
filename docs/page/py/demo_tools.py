"""도구 실험대: MCP 도구 함수 12개(분야마다 6개)를 입력 글 그대로 부른다.

MCP 프로토콜(stdio 서버)은 띄우지 않는다. 서버가 등록하는 같은 함수를 직접 부른다.
빈 칸이고 기본값이 있으면 기본값을 쓴다. 정수 칸은 숫자 글만 정수로 바꾸고,
그 밖의 글은 그대로 넘겨 저장소 코드가 내는 오류 꼴을 그대로 보인다.
"""

import inspect
import json
import re

from demo_runtime import describe_error, to_json
from maintenance_audit.listing.tools import LISTING_TOOLS
from maintenance_audit.tools import ALL_TOOLS

_TOOLS = {tool.__name__: tool for tool in ALL_TOOLS + LISTING_TOOLS}
_INTEGER_TEXT = re.compile(r"-?\d+")


def _annotation_text(annotation):
    if annotation is inspect.Parameter.empty:
        return ""
    return getattr(annotation, "__name__", None) or str(annotation)


def tool_specs():
    """도구마다 이름·설명·매개변수(이름, 형, 기본값, 필수 여부)를 함수 서명에서 읽는다."""
    specs = []
    for name, tool in _TOOLS.items():
        params = []
        for param in inspect.signature(tool).parameters.values():
            required = param.default is inspect.Parameter.empty
            params.append({"name": param.name, "type": _annotation_text(param.annotation),
                           "required": required, "default": None if required else param.default})
        specs.append({"name": name, "doc": inspect.getdoc(tool), "params": params})
    return to_json(specs)


def _coerce(param, value):
    if param.annotation is int and isinstance(value, str) and _INTEGER_TEXT.fullmatch(value.strip()):
        return int(value.strip())
    return value


def _call_text(name, kwargs):
    args = ", ".join(f"{key}={value!r}" for key, value in kwargs.items())
    return f"{name}({args})"


def call_tool(name, args_json):
    """args_json: {매개변수 이름: 입력 글}. 돌려줌: {call, result} 또는 {call, raised}."""
    tool = _TOOLS.get(name)
    if tool is None:
        return to_json({"call": name, "raised": {"type": "KeyError", "message": f"없는 도구: {name}"}})
    given = json.loads(args_json)
    kwargs = {}
    for param in inspect.signature(tool).parameters.values():
        if param.name not in given:
            continue
        value = given[param.name]
        if value == "" and param.default is not inspect.Parameter.empty:
            continue
        kwargs[param.name] = _coerce(param, value)
    call = _call_text(name, kwargs)
    try:
        return to_json({"call": call, "result": tool(**kwargs)})
    except Exception as exc:  # 저장소 코드가 낸 예외를 화면에 그대로 보인다
        return to_json({"call": call, "raised": describe_error(exc)})
