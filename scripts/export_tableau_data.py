"""Tableau Public용 CSV 네 개를 build/tableau/ 아래에 만든다.

사용: python scripts/export_tableau_data.py [데이터베이스 경로]
만드는 파일(모두 긴 꼴): recurrence.csv, mismatch.csv, pipeline_stages.csv, close_text_failures.csv
"""

import sys

from maintenance_audit.db import REPO_ROOT
from maintenance_audit.export.constants import TABLEAU_DIR
from maintenance_audit.export.tables import build_tables
from maintenance_audit.export.tableau import write_tableau_files


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    tables = build_tables(argv[0] if argv else None)
    for path, count in write_tableau_files(tables, REPO_ROOT / TABLEAU_DIR).items():
        print(f"{path.relative_to(REPO_ROOT)}: {count}행")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
