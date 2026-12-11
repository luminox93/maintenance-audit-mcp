"""두 번째 판정기 시험. 시험 안에서 가짜 /v1/systemone 서버를 띄운다(바깥 호출 없음)."""

import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from maintenance_audit.constants import (
    SECOND_OPINION_PATH_ENV,
    SECOND_OPINION_QUESTION,
    SECOND_OPINION_URL_ENV,
)
from maintenance_audit.pipeline.check import check
from maintenance_audit.pipeline.judge import judge
from maintenance_audit.pipeline.second_opinion import (
    SecondOpinion,
    ask_noul,
    second_opinion_from_env,
)


class FakeServer:
    """받은 요청을 적어 두고, 정한 상태 코드와 noul 값으로 답한다."""

    def __init__(self, status=200, noul=0.9):
        self.status, self.noul, self.requests = status, noul, []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers["Content-Length"])
                fake.requests.append({"path": self.path, "headers": dict(self.headers),
                                      "body": json.loads(self.rfile.read(length))})
                body = json.dumps({"model": "jev-1.14.0", "answers": {
                    SECOND_OPINION_QUESTION: {"type": "noul", "noul": fake.noul}},
                    "usage": {"input_tokens": 1, "output_tokens": 1}}).encode()
                self.send_response(fake.status)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.httpd = HTTPServer(("localhost", 0), Handler)
        self.url = f"http://localhost:{self.httpd.server_port}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture
def server():
    fake = FakeServer()
    yield fake
    fake.close()


def _free_port_url():
    with socket.socket() as sock:
        sock.bind(("localhost", 0))
        return f"http://localhost:{sock.getsockname()[1]}"


def test_request_shape_matches_official_example(server):
    """요청 본문이 공식 noul 예제 꼴(model·state·questions)이고 키는 Bearer 머리글로 간다."""
    value = ask_noul(server.url, "secret", "jev-latest", {"a": 1}, "Is it?")
    assert value == 0.9
    sent = server.requests[0]
    assert sent["path"] == "/v1/systemone"
    assert sent["headers"]["Authorization"] == "Bearer secret"
    assert sent["body"] == {"model": "jev-latest", "state": {"a": 1}, "questions": {
        SECOND_OPINION_QUESTION: {"type": "noul", "instructions": "Is it?"}}}


def _rule_view(results):
    return [(r["request_id"], r["passed"], r["failures"]) for r in results]


@pytest.mark.parametrize("failure", ["http_500", "refused"])
def test_failure_returns_none_and_keeps_rule_result(generated, conn, failure):
    """500·접속 거부면 noul이 None이고 규칙 검사 결과는 꺼짐일 때와 같다."""
    fake = FakeServer(status=500)
    url = fake.url if failure == "http_500" else _free_port_url()
    decisions = judge(conn)
    try:
        with_opinion = check(generated["db"], decisions, SecondOpinion(url, None, "jev-latest"))
    finally:
        fake.close()
    baseline = check(generated["db"], decisions, opinion=False)
    assert _rule_view(with_opinion) == _rule_view(baseline)
    assert all(r["second_opinion"]["noul"] is None for r in with_opinion)
    assert not any(r["second_opinion"]["needs_human"] for r in with_opinion)


def test_disagreement_marks_needs_human_without_changing_passed(generated, conn, server):
    """두 번째 판정이 늘 yes(0.9)면 규칙이 실패시킨 건만 needs_human이고 passed는 그대로다."""
    results = check(generated["db"], judge(conn), SecondOpinion(server.url, None, "jev-latest"))
    assert all(r["second_opinion"]["noul"] == 0.9 for r in results)
    assert [r["second_opinion"]["needs_human"] for r in results] == [
        not r["passed"] for r in results]
    assert sum(r["passed"] for r in results) == 5


def test_off_by_default_makes_no_call(generated, conn, server, monkeypatch):
    """주소 환경 변수가 없으면 호출 0, 참고 칸도 없다."""
    monkeypatch.delenv(SECOND_OPINION_URL_ENV, raising=False)
    results = check(generated["db"], judge(conn))
    assert server.requests == []
    assert all("second_opinion" not in r for r in results)


def test_path_env_changes_endpoint_only(server):
    """경로 환경 변수를 주면 그 경로로 보내고, 주지 않으면 기본 /v1/systemone이다."""
    env = {SECOND_OPINION_URL_ENV: server.url}
    assert second_opinion_from_env(env).ask({"a": 1}) == 0.9
    assert second_opinion_from_env({**env, SECOND_OPINION_PATH_ENV: "/alpha/decisions"}).ask(
        {"a": 1}) == 0.9
    assert [r["path"] for r in server.requests] == ["/v1/systemone", "/alpha/decisions"]
    assert server.requests[0]["body"] == server.requests[1]["body"]
