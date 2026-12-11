"""Graph 요청 꼴 만들기(순수 함수). 꼴은 공식 문서 예제를 따른다.

출처(모두 graph-rest-1.0):
- 파일 올리기: https://learn.microsoft.com/en-us/graph/api/driveitem-put-content
- 파일 내려받기: https://learn.microsoft.com/en-us/graph/api/driveitem-get-content
- 세션: https://learn.microsoft.com/en-us/graph/api/workbook-createsession
- 시트 더하기: https://learn.microsoft.com/en-us/graph/api/worksheetcollection-add
- 칸 쓰기: https://learn.microsoft.com/en-us/graph/api/range-update
- 쓴 범위 읽기: https://learn.microsoft.com/en-us/graph/api/worksheet-usedrange
- 공유 링크: https://learn.microsoft.com/en-us/graph/api/driveitem-createlink
"""

import urllib.parse
from dataclasses import dataclass

from .constants import XLSX_CONTENT_TYPE
from .xlsx import column_letter

OK = (200,)
OK_OR_CREATED = (200, 201)


@dataclass
class GraphRequest:
    method: str
    path: str
    json: object = None
    raw: bytes = None
    content_type: str = None
    expect: tuple = OK


def item_path(remote_path):
    """/me/drive/root:/{item-path}: 꼴. 경로 낱말마다 주소 부호화한다."""
    quoted = "/".join(urllib.parse.quote(part) for part in remote_path.strip("/").split("/"))
    return f"/me/drive/root:/{quoted}:"


def workbook_path(remote_path):
    return item_path(remote_path) + "/workbook"


def sheet_path(remote_path, sheet):
    return f"{workbook_path(remote_path)}/worksheets/{urllib.parse.quote(sheet)}"


def range_address(row_count, column_count):
    """A1부터 row_count행·column_count칸을 덮는 주소: (3, 2) → A1:B3."""
    return f"A1:{column_letter(column_count - 1)}{row_count}"


def upload_file(remote_path, data):
    """PUT /me/drive/root:/{path}:/content. 없으면 만들고 있으면 내용을 바꾼다."""
    return GraphRequest("PUT", item_path(remote_path) + "/content", raw=data,
                        content_type=XLSX_CONTENT_TYPE, expect=OK_OR_CREATED)


def download_file(remote_path):
    """GET .../content. 302 넘겨주기의 Location이 미리 인증된 내려받기 주소다."""
    return GraphRequest("GET", item_path(remote_path) + "/content", expect=(200, 302))


def create_session(remote_path):
    return GraphRequest("POST", workbook_path(remote_path) + "/createSession",
                        json={"persistChanges": True}, expect=OK_OR_CREATED)


def close_session(remote_path):
    return GraphRequest("POST", workbook_path(remote_path) + "/closeSession", json={},
                        expect=(200, 204))


def list_sheets(remote_path):
    return GraphRequest("GET", workbook_path(remote_path) + "/worksheets")


def add_sheet(remote_path, name):
    return GraphRequest("POST", workbook_path(remote_path) + "/worksheets/add",
                        json={"name": name}, expect=OK_OR_CREATED)


def write_range(remote_path, sheet, values):
    """PATCH .../worksheets/{name}/range(address='A1:..') 본문 {"values": [[...]]}.

    공식 문서: values 안 null은 "바꾸지 않음"이라 빈 칸은 ""로 보낸다.
    """
    width = max(len(row) for row in values)
    cleaned = [["" if v is None else v for v in row] + [""] * (width - len(row)) for row in values]
    address = range_address(len(cleaned), width)
    return GraphRequest("PATCH", f"{sheet_path(remote_path, sheet)}/range(address='{address}')",
                        json={"values": cleaned})


def used_range(remote_path, sheet):
    return GraphRequest("GET", f"{sheet_path(remote_path, sheet)}/usedRange(valuesOnly=true)")


def item_metadata(remote_path):
    return GraphRequest("GET", item_path(remote_path))


def create_view_link(item_id, scope):
    """POST /me/drive/items/{id}/createLink 본문 {"type": "view", "scope": ...}. scope가 비면 넣지 않는다."""
    body = {"type": "view"}
    if scope:
        body["scope"] = scope
    return GraphRequest("POST", f"/me/drive/items/{urllib.parse.quote(item_id)}/createLink",
                        json=body, expect=OK_OR_CREATED)
