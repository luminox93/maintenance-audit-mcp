"""파이프라인 결과를 OneDrive의 엑셀 통합 문서에 쓰고, 다시 읽어 대조하고, 보기 전용 링크를 만든다.

두 방식(공식 문서 사실, 2026-12 확인):
- workbook: 엑셀 통합 문서 API로 칸을 쓰고 usedRange로 다시 읽는다. 공식 문서는 이 API가
  회사·학교(OneDrive for Business·SharePoint) 파일만 지원한다고 적는다.
  https://learn.microsoft.com/en-us/graph/api/resources/excel
- file: 다 채운 .xlsx를 올리고 다시 내려받아 읽는다. 파일 올리기·내려받기·링크는 개인 계정도 지원한다.
auto는 workbook을 먼저 해 보고, 401이 아닌 Graph 오류가 나면 file로 바꾼다.
"""

from dataclasses import dataclass, field

from . import graph_requests as req
from .constants import MODE_AUTO, MODE_FILE, MODE_WORKBOOK, MODES
from .graph_http import GraphError
from .xlsx import build_xlsx, read_xlsx

UNAUTHORIZED = 401


@dataclass
class SheetCheck:
    rows_written: int
    rows_read: int
    first_difference: object = None

    @property
    def ok(self):
        return self.rows_written == self.rows_read and self.first_difference is None


@dataclass
class ExportReport:
    mode: str
    item_id: str = ""
    link: str = ""
    fallback_reason: str = ""
    sheets: dict = field(default_factory=dict)

    @property
    def ok(self):
        return bool(self.sheets) and all(check.ok for check in self.sheets.values())


def normalize(value):
    """엑셀이 돌려주는 값과 보낸 값을 같은 글로 맞춘다: None·"" → "", 4.0 → "4"."""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value)


def compare(written, read):
    """머리 행 포함 2차원 값 두 개를 칸마다 대조한다. 뒤쪽 빈 칸은 없는 것으로 본다."""
    def trimmed(rows):
        result = [[normalize(v) for v in row] for row in rows]
        result = [row[:max((i + 1 for i, v in enumerate(row) if v), default=0)] for row in result]
        while result and not result[-1]:
            result.pop()
        return result

    left, right = trimmed(written), trimmed(read)
    check = SheetCheck(rows_written=len(left), rows_read=len(right))
    for r in range(max(len(left), len(right))):
        a = left[r] if r < len(left) else []
        b = right[r] if r < len(right) else []
        for c in range(max(len(a), len(b))):
            va, vb = (a[c] if c < len(a) else ""), (b[c] if c < len(b) else "")
            if va != vb:
                check.first_difference = {"row": r + 1, "column": c + 1,
                                          "written": va, "read": vb}
                return check
    return check


def _write_with_workbook_api(client, remote_path, sheets):
    """빈 시트만 있는 파일을 올린 뒤 세션 안에서 칸을 쓰고 다시 읽는다."""
    uploaded = client.call(req.upload_file(remote_path, build_xlsx({n: [] for n in sheets}))).json()
    session = client.call(req.create_session(remote_path)).json()["id"]
    try:
        existing = {s["name"] for s in client.call(req.list_sheets(remote_path), session)
                    .json().get("value", [])}
        for name in sheets:
            if name not in existing:
                client.call(req.add_sheet(remote_path, name), session)
        read = {}
        for name, values in sheets.items():
            client.call(req.write_range(remote_path, name, values), session)
            read[name] = client.call(req.used_range(remote_path, name), session).json()["values"]
    finally:
        try:
            client.call(req.close_session(remote_path), session)
        except GraphError:
            pass  # 세션 닫기 실패는 쓴 내용에 영향이 없다(persistChanges=true). 앞 오류를 가리지 않는다.
    return uploaded, read


def _write_as_file(client, remote_path, sheets):
    """다 채운 파일을 올리고 내려받아 읽는다."""
    uploaded = client.call(req.upload_file(remote_path, build_xlsx(sheets))).json()
    response = client.call(req.download_file(remote_path))
    location = response.header("Location")
    data = client.download(location) if response.status == 302 and location else response.body
    return uploaded, read_xlsx(data)


def export_to_excel(client, sheets, remote_path, mode=MODE_AUTO, link_scope=None):
    """sheets: {시트 이름: 머리 행 포함 2차원 값}. ExportReport를 돌려준다."""
    if mode not in MODES:
        raise ValueError(f"mode는 {', '.join(MODES)} 가운데 하나: {mode!r}")
    report = ExportReport(mode=MODE_FILE if mode == MODE_FILE else MODE_WORKBOOK)
    if mode == MODE_FILE:
        uploaded, read = _write_as_file(client, remote_path, sheets)
    else:
        try:
            uploaded, read = _write_with_workbook_api(client, remote_path, sheets)
        except GraphError as exc:
            if mode == MODE_WORKBOOK or exc.status == UNAUTHORIZED:
                raise
            report.mode, report.fallback_reason = MODE_FILE, str(exc)
            uploaded, read = _write_as_file(client, remote_path, sheets)
    report.item_id = uploaded["id"]
    for name, values in sheets.items():
        report.sheets[name] = compare(values, read.get(name, []))
    link = client.call(req.create_view_link(report.item_id, link_scope)).json()
    report.link = link.get("link", {}).get("webUrl", "")
    return report
