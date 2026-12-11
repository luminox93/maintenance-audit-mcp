"""두 번째 판정기(선택 기능). `/v1/systemone` 꼴 API에 yes/no(noul) 질문 하나를 보낸다.

표준 라이브러리만 쓴다. 네트워크 오류·4xx·5xx·꼴이 틀린 응답은 예외 대신 None을 돌려준다.
None이면 규칙 검사 결과는 그대로다.
"""

import json
import os
import statistics
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from ..constants import (
    SECOND_OPINION_DEFAULT_MODEL,
    SECOND_OPINION_INSTRUCTIONS,
    SECOND_OPINION_KEY_ENV,
    SECOND_OPINION_MODEL_ENV,
    SECOND_OPINION_PATH,
    SECOND_OPINION_PATH_ENV,
    SECOND_OPINION_QUESTION,
    SECOND_OPINION_TIMEOUT_SECONDS,
    SECOND_OPINION_URL_ENV,
    SECOND_OPINION_YES_THRESHOLD,
)


def build_request_body(model, state, instructions, criteria=None):
    question = {"type": "noul", "instructions": instructions}
    if criteria:
        question["criteria"] = criteria
    return {"model": model, "state": state,
            "questions": {SECOND_OPINION_QUESTION: question}}


def post_systemone(base_url, api_key, body, timeout=SECOND_OPINION_TIMEOUT_SECONDS,
                   path=SECOND_OPINION_PATH):
    """요청 본문을 보내고 응답 JSON 전체를 돌려준다. 실패하면 None.

    path: 공급처마다 다른 끝점 경로(예: `/v1/systemone`, `/alpha/decisions`).
    """
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = urllib.request.Request(base_url.rstrip("/") + path,
                                     data=json.dumps(body).encode("utf-8"),
                                     headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError):
        return None
    return payload if isinstance(payload, dict) else None


def read_noul(payload):
    """응답에서 noul 값(0~1)을 읽는다. 꼴이 틀리면 None."""
    try:
        value = payload["answers"][SECOND_OPINION_QUESTION]["noul"]
    except (KeyError, TypeError):
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if 0.0 <= value <= 1.0 else None


def ask_noul(base_url, api_key, model, state, instructions,
             timeout=SECOND_OPINION_TIMEOUT_SECONDS, criteria=None, path=SECOND_OPINION_PATH):
    """yes일 확률(0~1)을 돌려준다. 실패하면 None."""
    body = build_request_body(model, state, instructions, criteria)
    return read_noul(post_systemone(base_url, api_key, body, timeout, path))


@dataclass(frozen=True)
class SecondOpinion:
    base_url: str
    api_key: str | None
    model: str
    threshold: float = SECOND_OPINION_YES_THRESHOLD
    path: str = SECOND_OPINION_PATH

    def ask(self, state):
        return ask_noul(self.base_url, self.api_key, self.model, state,
                        SECOND_OPINION_INSTRUCTIONS, path=self.path)


def second_opinion_from_env(environ=None):
    """주소 환경 변수가 없으면 None(기본 꺼짐, 호출 0)."""
    environ = os.environ if environ is None else environ
    base_url = environ.get(SECOND_OPINION_URL_ENV)
    if not base_url:
        return None
    return SecondOpinion(base_url=base_url,
                         api_key=environ.get(SECOND_OPINION_KEY_ENV) or None,
                         model=environ.get(SECOND_OPINION_MODEL_ENV) or SECOND_OPINION_DEFAULT_MODEL,
                         path=environ.get(SECOND_OPINION_PATH_ENV) or SECOND_OPINION_PATH)


@dataclass(frozen=True)
class RecordingOpinion(SecondOpinion):
    """SecondOpinion과 같게 묻되, 요청마다 걸린 시간(초)과 응답 usage를 적는다(실행 기록용)."""

    def __post_init__(self):
        object.__setattr__(self, "log", [])

    def ask(self, state, instructions=SECOND_OPINION_INSTRUCTIONS, criteria=None):
        started = time.monotonic()
        payload = post_systemone(self.base_url, self.api_key,
                                 build_request_body(self.model, state, instructions, criteria),
                                 path=self.path)
        usage = (payload or {}).get("usage") or {}
        self.log.append({"seconds": time.monotonic() - started,
                         "input_tokens": usage.get("input_tokens"), "cost": usage.get("cost")})
        return read_noul(payload)

    def take_measure(self):
        """지금까지 적은 요청을 묶어 돌려주고 비운다. 비용은 백만분의 1달러 단위, 없으면(로컬 서버) None."""
        log = list(self.log)
        self.log.clear()
        if not log:
            return {"requests": 0, "median_seconds": None, "input_tokens": None, "cost_micro_usd": None}
        costs = [e["cost"] for e in log if e["cost"] is not None]
        tokens = [e["input_tokens"] for e in log if e["input_tokens"] is not None]
        return {"requests": len(log),
                "median_seconds": round(statistics.median(e["seconds"] for e in log), 3),
                "input_tokens": sum(tokens) if tokens else None,
                "cost_micro_usd": round(sum(costs) * 1e6, 3) if costs else None}
