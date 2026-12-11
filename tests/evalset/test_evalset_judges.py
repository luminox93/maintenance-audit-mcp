"""규칙 판정기 두 개의 손 예제, 모델 실행기의 state·다시 시도·이어 돌리기(네트워크 없음)."""

import json

from maintenance_audit.evalset import model_judge
from maintenance_audit.evalset.rules import normalized_check, strict_check

RECORD = {"ticket_id": "T-0001", "equipment_id": "R-012", "symptom": "센서 오류",
          "detail": "센서 오류 알림 뒤 정지. 점검자 확인함", "action": "센서 재보정", "part_id": None,
          "performed_date": "2025-03-04", "opened_at": "2025-03-04T10:00",
          "ticket_code_date": "2025-03-04", "status_title": "복구됨", "watch_days": 7}
EMPTY = {"later_tickets": [], "ledger": [], "activity_log": [], "handover": []}


def _case(text, context=EMPTY, case_id="E-0001"):
    return {"case_id": case_id, "text": text, "record": RECORD, "context": context,
            "truth": "correct", "kind": "none", "note": "숨긴 값"}


def test_strict_needs_exact_five_fields():
    assert strict_check(_case("R-012 | 센서 오류 | 센서 재보정 | 없음 | 2025-03-04"))[0] == "correct"
    assert strict_check(_case("R-012 | 센서 오류 | 센서 재보정 | 없음 | 2025.3.4"))[1] == ["wrong_date"]
    assert strict_check(_case("R-012 센서 오류, 센서 재보정"))[0] == "unknown"


def test_normalized_accepts_variants():
    for text in ("2025.3.4 | 12번 로봇 | 센서오류 | 센써 재보정함. | 없음",
                 "3월 4일 R-012: 센서 오류 확인, 센서 재보정 완료. 사용 부품 없음."):
        assert normalized_check(_case(text)) == ("correct", [])


def test_normalized_catches_and_defers():
    assert normalized_check(_case("R-012 | 센서 오류 | 센서 재보정 | 없음 | 2025-03-05"))[1] == ["wrong_date"]
    assert normalized_check(_case("R-012: 감지 값이 튀어 멈춤, 다시 맞춤. 부품 없음. 3/4"))[0] == "unknown"


def test_normalized_joins_other_sources():
    ledger = {**EMPTY, "ledger": [{"row": 1, "date": "2025-03-04", "equipment_id": "R-012",
                                   "action": "센서 교체", "part_id": "P-004"}]}
    later = {**EMPTY, "later_tickets": [{"ticket_id": "T-0002", "equipment_id": "R-012",
                                         "opened_at": "2025-03-06T09:00", "occurred_at": "2025-03-06T09:00",
                                         "text": "확인 결과 원인은 센서 오류"}]}
    text = "R-012 | 센서 오류 | 센서 재보정 | 없음 | 2025-03-04"
    assert "ledger_has_replacement" in normalized_check(_case(text, ledger))[1]
    assert "recurrence_in_later_ticket" in normalized_check(_case(text + " 재발 없음.", later))[1]


def test_model_state_hides_answer():
    case = _case("R-012 | 센서 오류 | 센서 재보정 | 없음 | 2025-03-04")
    for mode in model_judge.MODES:
        body = json.dumps(model_judge.request_body(case, mode, "m"), ensure_ascii=False)
        assert "숨긴 값" not in body and '"truth"' not in body and '"kind"' not in body


def test_retry_then_answer(monkeypatch):
    answers = iter([None, None, 0.7])
    monkeypatch.setattr(model_judge, "_ask_once", lambda endpoint, body: {"noul": next(answers)})
    waits = []
    assert model_judge.ask_with_retry({}, {}, sleep=waits.append) == {"noul": 0.7, "attempts": 3}
    assert len(waits) == 2


def test_resume_skips_finished_cases(monkeypatch, tmp_path):
    calls = []

    def fake(endpoint, body):
        calls.append(body)
        return {"noul": 0.9, "seconds": 0.1, "input_tokens": 10, "cost_micro_usd": 1.0}

    monkeypatch.setattr(model_judge, "_ask_once", fake)
    cases = [_case("가", case_id="E-0001"), _case("나", case_id="E-0002")]
    checkpoint = tmp_path / "run.jsonl"
    done, spent = model_judge.run_model(cases, {}, "m", ["baseline"], checkpoint)
    assert len(calls) == 2 and len(done) == 2 and spent == 2e-6
    done, _ = model_judge.run_model(cases, {}, "m", ["baseline", "two_lines"], checkpoint)
    assert len(calls) == 4 and len(done) == 4


def test_budget_stops_new_requests(monkeypatch, tmp_path):
    monkeypatch.setattr(model_judge, "_ask_once", lambda e, b: {"noul": 0.5, "cost_micro_usd": 2e6})
    cases = [_case("가", case_id=f"E-{n:04d}") for n in range(1, 6)]
    done, spent = model_judge.run_model(cases, {}, "m", ["baseline"], tmp_path / "r.jsonl",
                                        budget_usd=1.0, workers=1)
    assert len(done) == 1 and spent == 2.0
