"""Microsoft Graph 내보내기 시험. 바깥 호출 없이 가짜 전송으로 돈다.

요청 꼴의 기대값은 공식 문서 예제에서 옮겼다(출처는 graph_requests·graph_auth 머리글).
실제 호출 확인은 로그인 뒤 따로 한다.
"""

import json
import os
import stat
import urllib.parse

from maintenance_audit.export import graph_requests as req
from maintenance_audit.export.graph_auth import DeviceCodeAuth, TokenCache
from maintenance_audit.export.graph_excel import compare, export_to_excel
from maintenance_audit.export.graph_http import GraphClient, HttpResponse
from maintenance_audit.export.xlsx import build_xlsx, read_xlsx

BASE = "https://graph.example"
SHEETS = {"pipeline": [["stage", "count"], ["drafts", 12], ["executed", 5]],
          "mismatch": [["kind", "row_no"], ["missing_in_sheet", None]]}


def reply(status, payload=None, headers=None, body=None):
    data = body if body is not None else (json.dumps(payload).encode() if payload else b"")
    return HttpResponse(status, headers or {}, data)


class ScriptedTransport:
    """받은 요청을 적어 두고, 정해 둔 응답을 차례로 돌려준다."""

    def __init__(self, replies):
        self.replies, self.sent = list(replies), []

    def send(self, method, url, headers=None, body=None):
        self.sent.append({"method": method, "url": url, "headers": headers or {}, "body": body})
        return self.replies.pop(0)


class FakeGraph:
    """칸 쓰기를 기억했다가 usedRange로 돌려주는 가짜 Graph. workbook_status가 200이 아니면 통합 문서 API를 거절한다."""

    def __init__(self, workbook_status=200):
        self.workbook_status, self.sent, self.cells, self.file = workbook_status, [], {}, b""

    def send(self, method, url, headers=None, body=None):
        self.sent.append({"method": method, "url": url, "headers": headers or {}})
        path = urllib.parse.unquote(url.removeprefix(BASE))
        if url.startswith("https://download.example"):
            return reply(200, body=self.file)
        if method == "PUT":
            self.file = body
            return reply(201, {"id": "ITEM1"})
        if path.endswith(":/content"):
            return reply(302, headers={"Location": "https://download.example/f"})
        if "/workbook" in path and self.workbook_status != 200:
            return reply(self.workbook_status, {"error": {"code": "notSupported", "message": "x"}})
        if path.endswith("/createSession"):
            return reply(201, {"id": "S1", "persistChanges": True})
        if path.endswith("/worksheets"):
            return reply(200, {"value": [{"name": "pipeline"}, {"name": "mismatch"}]})
        sheet = path.split("/worksheets/")[-1].split("/")[0]
        if method == "PATCH":
            self.cells[sheet] = json.loads(body)["values"]
            return reply(200, {})
        if "usedRange" in path:  # 엑셀은 수를 float로 돌려줄 수 있다.
            return reply(200, {"values": [[float(v) if isinstance(v, int) else v for v in row]
                                          for row in self.cells[sheet]]})
        if path.endswith("/createLink"):
            return reply(201, {"link": {"type": "view", "webUrl": "https://view.example/x"}})
        return reply(204)


def test_request_shapes_follow_official_examples():
    path = "folder/a b.xlsx"
    patch = req.write_range(path, "pipeline", [["Hello", "100"], ["1/1/2016", None]])
    assert (patch.method, patch.path) == (
        "PATCH", "/me/drive/root:/folder/a%20b.xlsx:/workbook/worksheets/pipeline"
                 "/range(address='A1:B2')")
    assert patch.json == {"values": [["Hello", "100"], ["1/1/2016", ""]]}  # null은 "바꾸지 않음"
    assert req.create_session(path).json == {"persistChanges": True}
    assert req.add_sheet(path, "Sheet1").json == {"name": "Sheet1"}
    assert req.create_view_link("ID", "anonymous").json == {"type": "view", "scope": "anonymous"}
    assert "scope" not in req.create_view_link("ID", "").json
    upload = req.upload_file(path, b"x")
    assert (upload.method, upload.path) == ("PUT", "/me/drive/root:/folder/a%20b.xlsx:/content")


def test_device_flow_polls_then_caches_token_owner_only(tmp_path):
    transport = ScriptedTransport([
        reply(200, {"device_code": "DC", "user_code": "ABC", "interval": 5, "expires_in": 900,
                    "verification_uri": "https://login.example/device", "message": "코드 ABC"}),
        reply(400, {"error": "authorization_pending"}),
        reply(400, {"error": "slow_down"}),
        reply(200, {"access_token": "AT", "refresh_token": "RT", "expires_in": 3600}),
    ])
    slept, shown, cache_path = [], [], tmp_path / "cfg" / "token.json"
    auth = DeviceCodeAuth(transport, "CID", "consumers", TokenCache(cache_path),
                          show=shown.append, clock=lambda: 1000.0, sleep=slept.append)
    assert auth.token() == "AT"
    assert slept == [5, 5, 10]
    assert shown == ["코드 ABC"]
    first = transport.sent[0]
    assert first["url"] == "https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode"
    assert urllib.parse.parse_qs(first["body"].decode()) == {
        "client_id": ["CID"], "scope": ["Files.ReadWrite offline_access"]}
    poll = urllib.parse.parse_qs(transport.sent[1]["body"].decode())
    assert poll["grant_type"] == ["urn:ietf:params:oauth:grant-type:device_code"]
    assert stat.S_IMODE(os.stat(cache_path).st_mode) == 0o600
    again = DeviceCodeAuth(ScriptedTransport([]), "CID", "consumers", TokenCache(cache_path),
                           clock=lambda: 1000.0)
    assert again.token() == "AT"  # 캐시에서 읽고 요청을 보내지 않는다.


def test_expired_token_is_refreshed_without_device_code(tmp_path):
    cache = TokenCache(tmp_path / "t.json")
    cache.save({"client_id": "CID", "access_token": "OLD", "refresh_token": "RT", "expires_at": 0})
    transport = ScriptedTransport([reply(200, {"access_token": "NEW", "expires_in": 3600})])
    auth = DeviceCodeAuth(transport, "CID", "common", cache, clock=lambda: 5000.0)
    assert auth.token() == "NEW"
    fields = urllib.parse.parse_qs(transport.sent[0]["body"].decode())
    assert fields["grant_type"] == ["refresh_token"] and fields["refresh_token"] == ["RT"]


def test_workbook_mode_writes_reads_back_and_links():
    fake = FakeGraph()
    report = export_to_excel(GraphClient(fake, lambda: "AT", BASE), SHEETS, "d/r.xlsx", "auto")
    assert (report.mode, report.ok, report.link) == ("workbook", True, "https://view.example/x")
    assert report.sheets["pipeline"].rows_written == 3
    workbook_calls = [s for s in fake.sent if "/workbook/" in s["url"]
                      and not s["url"].endswith("/createSession")]
    assert all(s["headers"].get("workbook-session-id") == "S1" for s in workbook_calls)


def test_auto_falls_back_to_file_mode_and_keeps_token_off_download_host():
    fake = FakeGraph(workbook_status=400)
    report = export_to_excel(GraphClient(fake, lambda: "AT", BASE), SHEETS, "d/r.xlsx", "auto")
    assert (report.mode, report.ok) == ("file", True)
    assert "notSupported" in report.fallback_reason
    download = [s for s in fake.sent if s["url"].startswith("https://download.example")]
    assert download and "Authorization" not in download[0]["headers"]


def test_compare_reports_first_changed_cell_and_missing_row():
    written = SHEETS["pipeline"]
    changed = [["stage", "count"], ["drafts", 12.0], ["executed", 4]]
    assert compare(written, changed).first_difference == {
        "row": 3, "column": 2, "written": "5", "read": "4"}
    short = compare(written, written[:2])
    assert (short.rows_written, short.rows_read, short.ok) == (3, 2, False)
    assert compare(written, build_and_read(written)).ok


def build_and_read(values):
    return read_xlsx(build_xlsx({"s": values}))["s"]
