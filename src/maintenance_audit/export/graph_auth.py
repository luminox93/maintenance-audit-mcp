"""기기 코드 흐름으로 Microsoft Graph 토큰 받기. 토큰은 저장소 밖 파일에 캐시한다.

출처: https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-device-code
1. POST /{tenant}/oauth2/v2.0/devicecode (client_id, scope) → user_code, verification_uri, interval
2. 사용자가 브라우저에서 코드를 넣는 동안 POST /{tenant}/oauth2/v2.0/token 을 interval초마다 묻는다.
   authorization_pending 이면 다시 묻고, slow_down 이면 간격을 늘린다.
3. scope에 offline_access가 있으면 refresh_token이 온다. 다음 실행은 그것으로 새 토큰을 받는다.
"""

import json
import os
import time
from pathlib import Path

from .constants import (
    DEVICE_CODE_GRANT,
    DEVICE_CODE_PATH,
    GRAPH_SCOPES,
    LOGIN_BASE,
    PENDING_ERRORS,
    REFRESH_GRANT,
    SLOW_DOWN_ERROR,
    SLOW_DOWN_EXTRA_SECONDS,
    TOKEN_CACHE_MODE,
    TOKEN_EXPIRY_MARGIN_SECONDS,
    TOKEN_PATH,
)
from .graph_http import GraphError, error_from, form_body

FORM_HEADERS = {"Content-Type": "application/x-www-form-urlencoded"}


def device_code_request(tenant, client_id, scopes=GRAPH_SCOPES):
    """(method, url, body 필드) — 공식 문서 예제 꼴."""
    return ("POST", LOGIN_BASE + DEVICE_CODE_PATH.format(tenant=tenant),
            {"client_id": client_id, "scope": scopes})


def token_poll_request(tenant, client_id, device_code):
    return ("POST", LOGIN_BASE + TOKEN_PATH.format(tenant=tenant),
            {"grant_type": DEVICE_CODE_GRANT, "client_id": client_id, "device_code": device_code})


def refresh_request(tenant, client_id, refresh_token, scopes=GRAPH_SCOPES):
    return ("POST", LOGIN_BASE + TOKEN_PATH.format(tenant=tenant),
            {"grant_type": REFRESH_GRANT, "client_id": client_id,
             "refresh_token": refresh_token, "scope": scopes})


class TokenCache:
    """JSON 파일 하나. 주인만 읽고 쓸 수 있게(0600) 만든다."""

    def __init__(self, path):
        self.path = Path(path)

    def load(self):
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def save(self, data):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, TOKEN_CACHE_MODE)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        os.chmod(self.path, TOKEN_CACHE_MODE)


class DeviceCodeAuth:
    """token() 하나로 쓸 수 있는 접근 토큰을 돌려준다(캐시 → 새로 고침 → 기기 코드 차례)."""

    def __init__(self, transport, client_id, tenant, cache, show=print,
                 clock=time.time, sleep=time.sleep):
        if not client_id:
            raise ValueError("클라이언트 ID가 없다. 환경 변수로 넣는다.")
        self.transport, self.client_id, self.tenant, self.cache = transport, client_id, tenant, cache
        self.show, self.clock, self.sleep = show, clock, sleep
        self._current = None

    def _post(self, spec):
        method, url, fields = spec
        return self.transport.send(method, url, dict(FORM_HEADERS), form_body(fields)), url

    def _store(self, payload):
        data = {"client_id": self.client_id, "tenant": self.tenant,
                "access_token": payload["access_token"],
                "refresh_token": payload.get("refresh_token"),
                "expires_at": self.clock() + int(payload.get("expires_in", 0))}
        self.cache.save(data)
        self._current = data
        return data["access_token"]

    def _usable(self, data):
        return (data and data.get("client_id") == self.client_id
                and data.get("expires_at", 0) - TOKEN_EXPIRY_MARGIN_SECONDS > self.clock())

    def _refresh(self, data):
        response, _ = self._post(refresh_request(self.tenant, self.client_id,
                                                 data["refresh_token"]))
        return self._store(response.json()) if response.status == 200 else None

    def device_flow(self):
        response, url = self._post(device_code_request(self.tenant, self.client_id))
        if response.status != 200:
            raise error_from(response, url)
        start = response.json()
        self.show(start.get("message") or
                  f"{start['verification_uri']} 에서 코드 {start['user_code']} 를 넣는다.")
        interval = int(start.get("interval", 5))
        deadline = self.clock() + int(start.get("expires_in", 900))
        while self.clock() < deadline:
            self.sleep(interval)
            poll, url = self._post(token_poll_request(self.tenant, self.client_id,
                                                      start["device_code"]))
            if poll.status == 200:
                return self._store(poll.json())
            error = error_from(poll, url)
            if error.code == SLOW_DOWN_ERROR:
                interval += SLOW_DOWN_EXTRA_SECONDS
            elif error.code not in PENDING_ERRORS:
                raise error
        raise GraphError(0, "expired_token", "기기 코드 시간이 지났다. 다시 실행한다.", url)

    def token(self):
        if self._usable(self._current):
            return self._current["access_token"]
        cached = self.cache.load()
        if self._usable(cached):
            self._current = cached
            return cached["access_token"]
        if cached and cached.get("client_id") == self.client_id and cached.get("refresh_token"):
            refreshed = self._refresh(cached)
            if refreshed:
                return refreshed
        return self.device_flow()
