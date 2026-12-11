"""표준 라이브러리만으로 작은 .xlsx를 만들고 읽는다(Office Open XML 최소 꼴).

만들기: 글은 inlineStr, 수는 n 칸. 꾸밈(styles)은 넣지 않는다.
읽기: inlineStr·공유 문자열(s)·수 칸을 읽는다. 엑셀이 다시 저장한 파일도 읽을 수 있다.
"""

import io
import re
import zipfile
from xml.etree import ElementTree
from xml.sax.saxutils import escape

MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
NS = {"m": MAIN_NS}
CELL_REF_RE = re.compile(r"^([A-Z]+)(\d+)$")

CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
    "{overrides}</Types>")
SHEET_OVERRIDE = ('<Override PartName="/xl/worksheets/sheet{n}.xml" ContentType='
                  '"application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
ROOT_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    f'<Relationships xmlns="{PKG_REL_NS}">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
    'relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
SHEET_REL = ('<Relationship Id="rId{n}" Type="http://schemas.openxmlformats.org/officeDocument/'
             '2006/relationships/worksheet" Target="worksheets/sheet{n}.xml"/>')


def column_letter(index):
    """0부터 세는 칸 번호를 엑셀 칸 글자로: 0 → A, 26 → AA."""
    letters = ""
    index += 1
    while index:
        index, rest = divmod(index - 1, 26)
        letters = chr(ord("A") + rest) + letters
    return letters


def column_index(letters):
    index = 0
    for char in letters:
        index = index * 26 + (ord(char) - ord("A") + 1)
    return index - 1


def _cell_xml(ref, value):
    if value is None or value == "":
        return ""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(value))}</t></is></c>'
    return f'<c r="{ref}"><v>{value}</v></c>'


def _sheet_xml(values):
    rows = []
    for r, row in enumerate(values, start=1):
        cells = "".join(_cell_xml(f"{column_letter(c)}{r}", v) for c, v in enumerate(row))
        rows.append(f'<row r="{r}">{cells}</row>')
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<worksheet xmlns="{MAIN_NS}"><sheetData>{"".join(rows)}</sheetData></worksheet>')


def build_xlsx(sheets):
    """sheets: {시트 이름: 2차원 값 목록}(순서 유지). .xlsx 바이트를 돌려준다."""
    names = list(sheets)
    numbers = range(1, len(names) + 1)
    workbook = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                f'<workbook xmlns="{MAIN_NS}" xmlns:r="{REL_NS}"><sheets>'
                + "".join(f'<sheet name="{escape(name)}" sheetId="{n}" r:id="rId{n}"/>'
                          for n, name in zip(numbers, names))
                + "</sheets></workbook>")
    workbook_rels = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                     f'<Relationships xmlns="{PKG_REL_NS}">'
                     + "".join(SHEET_REL.format(n=n) for n in numbers) + "</Relationships>")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", CONTENT_TYPES.format(
            overrides="".join(SHEET_OVERRIDE.format(n=n) for n in numbers)))
        archive.writestr("_rels/.rels", ROOT_RELS)
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        for n, name in zip(numbers, names):
            archive.writestr(f"xl/worksheets/sheet{n}.xml", _sheet_xml(sheets[name]))
    return buffer.getvalue()


def _shared_strings(archive):
    if "xl/sharedStrings.xml" not in archive.namelist():
        return []
    root = ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))
    return ["".join(t.text or "" for t in si.iter(f"{{{MAIN_NS}}}t"))
            for si in root.findall("m:si", NS)]


def _cell_value(cell, shared):
    kind = cell.get("t")
    if kind == "inlineStr":
        return "".join(t.text or "" for t in cell.iter(f"{{{MAIN_NS}}}t"))
    raw = cell.findtext("m:v", default=None, namespaces=NS)
    if raw is None:
        return ""
    if kind == "s":
        return shared[int(raw)]
    if kind in ("str", "b", "e"):
        return raw
    number = float(raw)
    return int(number) if number.is_integer() else number


def _sheet_values(root, shared):
    grid = {}
    for cell in root.iter(f"{{{MAIN_NS}}}c"):
        letters, row = CELL_REF_RE.match(cell.get("r")).groups()
        grid[(int(row) - 1, column_index(letters))] = _cell_value(cell, shared)
    if not grid:
        return []
    height = max(r for r, _ in grid) + 1
    width = max(c for _, c in grid) + 1
    return [[grid.get((r, c), "") for c in range(width)] for r in range(height)]


def read_xlsx(data):
    """.xlsx 바이트를 {시트 이름: 2차원 값 목록}으로 읽는다. 빈 칸은 ""."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        shared = _shared_strings(archive)
        workbook = ElementTree.fromstring(archive.read("xl/workbook.xml"))
        rels = ElementTree.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        targets = {rel.get("Id"): rel.get("Target") for rel in rels}
        result = {}
        for sheet in workbook.find("m:sheets", NS):
            target = targets[sheet.get(f"{{{REL_NS}}}id")].lstrip("/")
            path = target if target.startswith("xl/") else f"xl/{target}"
            result[sheet.get("name")] = _sheet_values(
                ElementTree.fromstring(archive.read(path)), shared)
        return result
