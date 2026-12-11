"""내보내기 표·xlsx·Tableau CSV 시험. 임시 폴더의 seed 값 자료를 쓴다."""

import csv

from maintenance_audit.export.tableau import write_tableau_files
from maintenance_audit.export.tables import build_tables
from maintenance_audit.export.xlsx import build_xlsx, column_letter, read_xlsx
from maintenance_audit.pipeline.run import run_pipeline


def test_xlsx_round_trip_keeps_text_numbers_and_blank_cells():
    values = [["장비", "gap_days", "row_no"], ["R-001 & <x>", 4.8, None], ["", 12, 7]]
    read = read_xlsx(build_xlsx({"pipeline": values, "mismatch": []}))
    assert list(read) == ["pipeline", "mismatch"]
    assert read["pipeline"] == [["장비", "gap_days", "row_no"], ["R-001 & <x>", 4.8, ""],
                                ["", 12, 7]]
    assert [column_letter(i) for i in (0, 25, 26, 27)] == ["A", "Z", "AA", "AB"]


def test_tables_are_long_form_and_agree_with_pipeline_summary(generated, tmp_path):
    summary, detail = run_pipeline(generated["db"], build_dir=tmp_path / "a", opinion=False)
    tables = build_tables(generated["db"], build_dir=tmp_path / "b")
    stages = {(s, stage): count for s, _, stage, count in tables["pipeline"].rows}
    assert stages[("with_check", "executed")] == summary["executed"]
    assert stages[("without_check", "wrong_executions")] == \
        summary["without_check"]["wrong_executions"]
    kinds = [kind for _, kind in tables["close_text"].rows]
    assert len(kinds) == sum(summary["check"]["failures_by_kind"].values())

    written = write_tableau_files(tables, tmp_path / "tableau")
    for path, count in written.items():
        with open(path, encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.reader(handle))
        assert len(rows) == count + 1
