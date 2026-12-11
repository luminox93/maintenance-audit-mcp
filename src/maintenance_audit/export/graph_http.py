"""HTTP 층. 실제 전송(UrllibTransport)과 시험용 가짜 전송을 갈아 끼울 수 있게 나눈다.

전송은 send(method, url, headers, body) → HttpResponse 하나만 갖는다.
넘겨주기(302)는 따라가지 않는다. 내려받기 주소에 토큰을 보내지 않기 위해서다.
"""

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

from .constants import HTTP_TIMEOUT_SECONDS, SESSION_HEADER


@dataclass
class HttpResponse:
    status: int
    headers: dict = field(default_factory=dict)
    body: bytes = b""

    def json(self):
        return json.loads(self.body.decode("utf-8")) if self.body else {}

    def header(self, name):
        lowered = {k.lower(): v for k, v in self.headers.items()}
        return lowered.get(name.lower())


class GraphError(RuntimeError):
    """Graph·로그인 응답이 기대한 상태 코드가 아니다."""

    def __init__(self, status, code, message, url=""):
        super().__init__(f"{status} {code}: {message} ({url})")
        self.status, self.code, self.message, self.url = status, code, message, url


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class UrllibTransport:
    """표준 라이브러리 urllib 전송."""

    def __init__(self, timeout=HTTP_TIMEOUT_SECONDS):
        self.timeout = timeout
        self.opener = urllib.request.build_opener(_NoRedirect)

    def send(self, method, url, headers=None, body=None):
        request = urllib.request.Request(url, data=body, headers=headers or {}, method=method)
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                return HttpResponse(response.status, dict(response.headers), response.read())
        except urllib.error.HTTPError as exc:
            return HttpResponse(exc.code, dict(exc.headers or {}), exc.read() or b"")


def form_body(fields):
    return urllib.parse.urlencode(fields).encode("utf-8")


def error_from(response, url):
    """Graph 오류 꼴 {"error": {"code", "message"}}과 로그인 오류 꼴 {"error", "error_description"}을 함께 읽는다."""
    try:
        payload = response.json()
    except ValueError:
        payload = {}
    error = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(error, dict):
        return GraphError(response.status, error.get("code", ""), error.get("message", ""), url)
    return GraphError(response.status, error or "", payload.get("error_description", "")
                      if isinstance(payload, dict) else "", url)


class GraphClient:
    """토큰을 붙여 Graph를 부른다. 요청 꼴은 graph_requests의 GraphRequest가 정한다."""

    def __init__(self, transport, token_provider, base_url):
        self.transport, self.token_provider, self.base_url = transport, token_provider, base_url

    def call(self, request, session_id=None):
        url = self.base_url + request.path
        headers = {"Authorization": f"Bearer {self.token_provider()}"}
        if session_id:
            headers[SESSION_HEADER] = session_id
        body = request.raw
        if request.json is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(request.json).encode("utf-8")
        elif request.content_type:
            headers["Content-Type"] = request.content_type
        response = self.transport.send(request.method, url, headers, body)
        if response.status not in request.expect:
            raise error_from(response, url)
        return response

    def download(self, url):
        """미리 인증된 내려받기 주소. 토큰을 붙이지 않는다(공식 문서: 필요 없음)."""
        response = self.transport.send("GET", url, {}, None)
        if response.status != 200:
            raise error_from(response, url)
        return response.body
