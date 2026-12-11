"""헤드리스 크롬을 표준 라이브러리만으로 다룬다: --remote-debugging-pipe(fd 3 입력, fd 4 출력).

메시지는 JSON 하나 뒤에 NUL 바이트 하나다. 명령을 보내고 같은 id의 응답이 올 때까지 읽으며,
그 사이 이벤트는 events 목록에 쌓는다.
"""

import fcntl
import json
import os
import select
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

CHROME_ENV = "CHROME_PATH"
CHROME_CANDIDATES = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
)
HIGH_FD = 10
DEFAULT_TIMEOUT = 240


class CdpError(RuntimeError):
    pass


def find_chrome():
    for candidate in filter(None, (os.environ.get(CHROME_ENV),) + CHROME_CANDIDATES):
        path = candidate if Path(candidate).exists() else shutil.which(candidate)
        if path:
            return path
    raise CdpError(f"크롬을 찾지 못했다. 환경 변수 {CHROME_ENV}에 실행 파일 경로를 넣는다")


def _high(fd):
    """자식에게 넘길 끝을 높은 번호로 옮겨 fd 3·4와 겹치지 않게 한다."""
    moved = fcntl.fcntl(fd, fcntl.F_DUPFD, HIGH_FD)
    os.close(fd)
    return moved


class Chrome:
    def __init__(self, chrome=None, extra_args=()):
        self.profile = tempfile.mkdtemp(prefix="demo-page-check-")
        cmd_read, self._cmd_write = os.pipe()
        self._out_read, out_write = os.pipe()
        child_read, child_write = _high(cmd_read), _high(out_write)

        def wire():
            os.dup2(child_read, 3)
            os.dup2(child_write, 4)

        args = [chrome or find_chrome(), "--headless=new", "--remote-debugging-pipe",
                "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                f"--user-data-dir={self.profile}", *extra_args, "about:blank"]
        self.proc = subprocess.Popen(args, preexec_fn=wire, pass_fds=(3, 4),
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.close(child_read)
        os.close(child_write)
        self._buffer = b""
        self._next_id = 0
        self.events = []

    def _read_message(self, deadline):
        while b"\0" not in self._buffer:
            left = deadline - time.monotonic()
            if left <= 0:
                raise CdpError("크롬 응답 시간 초과")
            ready, _, _ = select.select([self._out_read], [], [], left)
            if ready:
                chunk = os.read(self._out_read, 1 << 20)
                if not chunk:
                    raise CdpError("크롬이 연결을 닫았다")
                self._buffer += chunk
        message, self._buffer = self._buffer.split(b"\0", 1)
        return json.loads(message)

    def send(self, method, params=None, session=None, timeout=DEFAULT_TIMEOUT):
        self._next_id += 1
        message = {"id": self._next_id, "method": method, "params": params or {}}
        if session:
            message["sessionId"] = session
        os.write(self._cmd_write, json.dumps(message).encode("utf-8") + b"\0")
        deadline = time.monotonic() + timeout
        while True:
            reply = self._read_message(deadline)
            if reply.get("id") == self._next_id:
                if "error" in reply:
                    raise CdpError(f"{method}: {reply['error']}")
                return reply.get("result", {})
            if "method" in reply:
                self.events.append(reply)

    def open_page(self, url):
        """새 탭을 열어 붙고, 콘솔·로그 이벤트를 켠 뒤 url로 간다. 세션 id를 돌려준다."""
        target = self.send("Target.createTarget", {"url": "about:blank"})["targetId"]
        session = self.send("Target.attachToTarget",
                            {"targetId": target, "flatten": True})["sessionId"]
        for method in ("Runtime.enable", "Log.enable", "Page.enable", "Network.enable"):
            self.send(method, session=session)
        self.send("Page.navigate", {"url": url}, session=session)
        return session

    def evaluate(self, session, expression, timeout=DEFAULT_TIMEOUT):
        """페이지에서 식을 돌린다(약속이면 기다림). 예외는 CdpError로 올린다."""
        result = self.send("Runtime.evaluate", {"expression": expression, "awaitPromise": True,
                                                "returnByValue": True}, session, timeout)
        if "exceptionDetails" in result:
            detail = result["exceptionDetails"]
            text = detail.get("exception", {}).get("description") or detail.get("text")
            raise CdpError(f"페이지 식 실패: {text}")
        return result["result"].get("value")

    def errors(self, session):
        """콘솔 오류, 잡히지 않은 예외, 브라우저 오류 기록."""
        found = []
        for event in self.events:
            if event.get("sessionId") != session:
                continue
            method, params = event["method"], event.get("params", {})
            if method == "Runtime.consoleAPICalled" and params.get("type") in ("error", "assert"):
                found.append("console: " + " ".join(str(a.get("value", a.get("description")))
                                                     for a in params.get("args", [])))
            elif method == "Runtime.exceptionThrown":
                found.append("exception: " + str(params["exceptionDetails"].get("text")))
            elif method == "Log.entryAdded" and params["entry"].get("level") == "error":
                found.append("log: " + str(params["entry"].get("text")))
        return found

    def close(self):
        try:
            self.send("Browser.close", timeout=10)
        except CdpError:
            pass
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        os.close(self._cmd_write)
        os.close(self._out_read)
        shutil.rmtree(self.profile, ignore_errors=True)
