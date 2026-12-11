"""문서·README의 평가 비율·건수·표가 결과 파일에서 다시 센 값(비율은 건수에서 한 번 반올림)과 같은지 본다."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from check_eval_numbers import check_all  # noqa: E402


def test_documented_rates_equal_recount():
    assert check_all() == []
