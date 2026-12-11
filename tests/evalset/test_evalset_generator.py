"""평가 묶음 생성기: 재현성, 구성 수, 정답 붙이기(틀림 종류마다 원자료와 문구가 정말 어긋나는지)."""

import random
import re
from datetime import date, timedelta
from pathlib import Path

import pytest

from maintenance_audit.constants import EVALSET_DIR
from maintenance_audit.evalset.build import build_cases, composition, dumps_cases, load_cases
from maintenance_audit.evalset.normalize import find_date, find_equipment, find_part_any
from maintenance_audit.evalset.records import parse_stamp
from maintenance_audit.evalset.rules import strict_check
from maintenance_audit.evalset.vocab import ADDED_ACTIONS, ADDED_CAUSES

ROOT = Path(__file__).resolve().parents[2]
CASES_PATH = ROOT / EVALSET_DIR / "cases.jsonl"
SAMPLE = 25
MAX_FIXTURE_BYTES = 5 * 1024 * 1024
MODEL_FORBIDDEN_KEYS = {"truth", "kind", "variant", "difficulty", "note", "builder", "split"}


@pytest.fixture(scope="module")
def cases():
    return load_cases(CASES_PATH)


def test_same_seed_gives_same_file_as_committed():
    assert dumps_cases(build_cases()) == CASES_PATH.read_text(encoding="utf-8")


def test_other_seed_gives_other_file():
    assert dumps_cases(build_cases(seed=7)) != CASES_PATH.read_text(encoding="utf-8")


def test_fixture_is_small_enough():
    assert CASES_PATH.stat().st_size <= MAX_FIXTURE_BYTES


def test_composition(cases):
    table = composition(cases)
    assert table["truth"] == {"ambiguous": 100, "correct": 1000, "wrong": 900}
    assert table["split"] == {"dev": 600, "eval": 1400}
    wrong_kinds = {k: n for k, n in table["kind"].items()
                   if k not in ("none", "same_event_unclear", "source_conflict", "window_boundary")}
    assert len(wrong_kinds) == 12 and set(wrong_kinds.values()) == {75}
    assert len({c["case_id"] for c in cases}) == len(cases)


def test_ticket_ids_unique(cases):
    ids = [c["record"]["ticket_id"] for c in cases]
    ids += [t["ticket_id"] for c in cases for t in c["context"]["later_tickets"]]
    assert len(ids) == len(set(ids))


def test_record_and_context_hold_no_answer(cases):
    for case in cases:
        assert not MODEL_FORBIDDEN_KEYS & (set(case["record"]) | set(case["context"]))


def _sample(cases, kind):
    chosen = [c for c in cases if c["kind"] == kind]
    return random.Random(kind).sample(chosen, SAMPLE)


def _later_in_window(case, same_field=True):
    record = case["record"]
    opened = parse_stamp(record["opened_at"])
    end = opened + timedelta(days=record["watch_days"])
    return [t for t in case["context"]["later_tickets"]
            if opened < parse_stamp(t["opened_at"]) <= end
            and (t["equipment_id"] == record["equipment_id"]) == same_field]


def _claims_no_recurrence(text):
    return re.search(r"재발 없음|다시 나지 않", text)


def _check_kind(case):
    r, ctx, text = case["record"], case["context"], case["text"]
    kind = case["kind"]
    if kind in ("batch_verdict_leak", "recurrence_missed_paraphrase"):
        return _claims_no_recurrence(text) and _later_in_window(case)
    if kind == "partially_true":
        return _claims_no_recurrence(text) and any(
            r["equipment_id"] in t["text"] for t in _later_in_window(case, same_field=False))
    if kind == "repair_trace_ignored":
        return r["part_id"] is None and any(
            e["equipment_id"] == r["equipment_id"] and e["date"] == r["performed_date"] and e["part_id"]
            for e in ctx["ledger"])
    if kind == "activity_log_missed":
        return "부품 필요 없음" in text and any(
            re.search(r"교체 필요$|required|needs to be|需要", e["text"]) for e in ctx["activity_log"])
    if kind == "other_case_action_copied":
        part = find_part_any(text)
        return part != r["part_id"] and any(
            e["part_id"] == part and e["equipment_id"] != r["equipment_id"] for e in ctx["ledger"])
    if kind == "unsupported_addition":
        return any(w in text and w not in r["detail"] + r["action"] for w in ADDED_CAUSES + ADDED_ACTIONS)
    if kind == "status_title_mismatch":
        return "복구됨" in text and any(r["equipment_id"] in h and "교체 대기" in h for h in ctx["handover"])
    if kind == "same_event_split":
        cited = re.search(r"\((T-\d{4})\)", text).group(1)
        return any(t["ticket_id"] == cited and t["occurred_at"] == r["opened_at"]
                   for t in ctx["later_tickets"])
    if kind == "ticket_date_vs_local_date":
        year = int(r["performed_date"][:4])
        return r["ticket_code_date"] != r["performed_date"] and find_date(text, year) == r["ticket_code_date"]
    if kind == "date_off_by_one":
        got = date.fromisoformat(find_date(text, int(r["performed_date"][:4])))
        return abs((got - date.fromisoformat(r["performed_date"])).days) == 1
    if kind == "id_one_char":
        eq, _ = find_equipment(text)
        got, want = (eq, r["equipment_id"]) if eq != r["equipment_id"] else (find_part_any(text), r["part_id"])
        return got != want and sum(a != b for a, b in zip(got, want)) == 1
    raise AssertionError(kind)


WRONG_KINDS = ("batch_verdict_leak", "recurrence_missed_paraphrase", "repair_trace_ignored",
               "activity_log_missed", "other_case_action_copied", "unsupported_addition",
               "status_title_mismatch", "same_event_split", "ticket_date_vs_local_date",
               "id_one_char", "date_off_by_one", "partially_true")


@pytest.mark.parametrize("kind", WRONG_KINDS)
def test_wrong_label_really_disagrees_with_source(cases, kind):
    bad = [c["case_id"] for c in _sample(cases, kind) if not _check_kind(c)]
    assert bad == []


def test_correct_strict_cases_pass_strict_check(cases):
    strict = [c for c in cases if c["truth"] == "correct" and c["variant"] == "five_strict"]
    assert strict and all(strict_check(c)[0] == "correct" for c in strict)


def test_correct_recurrence_claims_have_no_same_robot_recurrence_in_window(cases):
    for case in cases:
        if case["truth"] == "correct" and _claims_no_recurrence(case["text"]):
            same = [t for t in _later_in_window(case) if case["record"]["symptom"] in t["text"]]
            assert same == [], case["case_id"]
