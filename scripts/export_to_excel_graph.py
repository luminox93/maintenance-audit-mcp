"""파이프라인 결과를 OneDrive 엑셀 통합 문서에 쓰고 다시 읽어 대조한 뒤 보기 전용 링크를 만든다.

사용:
  export GRAPH_CLIENT_ID=<앱 등록의 응용 프로그램(클라이언트) ID>
  python scripts/export_to_excel_graph.py [--mode auto|workbook|file] [--path 폴더/파일.xlsx]

처음 실행하면 화면에 주소와 코드가 뜬다. 브라우저에서 그 주소를 열고 코드를 넣고 로그인한다.
토큰은 ~/.config/maintenance-audit/graph-token.json 에 캐시한다(저장소 밖, 주인만 읽기).
선택 환경 변수: GRAPH_TENANT(기본 common, 개인 계정 전용 앱이면 consumers),
GRAPH_LINK_SCOPE(기본 anonymous, 회사 계정에서 막히면 organization), GRAPH_TOKEN_CACHE.
"""

import argparse
import os
import sys

from maintenance_audit.export.constants import (
    CLIENT_ID_ENV,
    DEFAULT_LINK_SCOPE,
    DEFAULT_REMOTE_PATH,
    DEFAULT_TENANT,
    DEFAULT_TOKEN_CACHE,
    GRAPH_BASE,
    LINK_SCOPE_ENV,
    MODE_AUTO,
    MODES,
    SHEET_MISMATCH,
    SHEET_PIPELINE,
    TENANT_ENV,
    TOKEN_CACHE_ENV,
)
from maintenance_audit.export.graph_auth import DeviceCodeAuth, TokenCache
from maintenance_audit.export.graph_excel import export_to_excel
from maintenance_audit.export.graph_http import GraphClient, UrllibTransport
from maintenance_audit.export.tables import build_tables


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mode", choices=MODES, default=MODE_AUTO)
    parser.add_argument("--path", default=DEFAULT_REMOTE_PATH, help="OneDrive 안 파일 경로")
    parser.add_argument("--db", default=None, help="데이터베이스 경로(기본 data/maintenance.db)")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    client_id = os.environ.get(CLIENT_ID_ENV)
    if not client_id:
        print(f"환경 변수 {CLIENT_ID_ENV}가 없다. 앱 등록 화면의 클라이언트 ID를 넣는다.")
        return 2
    transport = UrllibTransport()
    auth = DeviceCodeAuth(transport, client_id, os.environ.get(TENANT_ENV, DEFAULT_TENANT),
                          TokenCache(os.environ.get(TOKEN_CACHE_ENV, DEFAULT_TOKEN_CACHE)))
    tables = build_tables(args.db)
    sheets = {SHEET_PIPELINE: tables["pipeline"].as_values(),
              SHEET_MISMATCH: tables["mismatch"].as_values()}
    report = export_to_excel(GraphClient(transport, auth.token, GRAPH_BASE), sheets, args.path,
                             args.mode, os.environ.get(LINK_SCOPE_ENV, DEFAULT_LINK_SCOPE))
    print(f"방식: {report.mode}" + (f" (바꾼 까닭: {report.fallback_reason})"
                                   if report.fallback_reason else ""))
    for name, check in report.sheets.items():
        state = "맞음" if check.ok else f"다름 {check.first_difference}"
        print(f"시트 {name}: 쓴 행 {check.rows_written}, 읽은 행 {check.rows_read}, {state}")
    print(f"보기 전용 링크: {report.link}")
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
