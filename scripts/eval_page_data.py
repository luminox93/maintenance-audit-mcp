"""데모 페이지 평가 절에 넣을 값: summary.json의 판정기별 성적·사람 검토 짜임과 틀림 종류별 표본.

cases.jsonl 전체는 넣지 않는다. 종류마다 평가용 건에서 번호가 앞선 SAMPLES_PER_KIND건만 뽑는다.
판정기 답(맞음·틀림·판단 못 함)은 여기서 Python으로 정한다. 페이지 JS는 값을 보이기만 한다.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))
from maintenance_audit.evalset.metrics import cascade, noul_to_preds, percent_text, rates  # noqa: E402

EVALSET_DIR = REPO_ROOT / "data" / "fixtures" / "evalset"
EVAL_SPLIT = "eval"
SAMPLES_PER_KIND = 3
RULE_JUDGES = ("strict", "normalized")
MODEL_JUDGES = (("laya", "baseline"), ("laya", "two_lines"), ("jev", "baseline"), ("jev", "two_lines"))
JUDGE_ORDER = RULE_JUDGES + tuple(f"{model}:{mode}" for model, mode in MODEL_JUDGES)
# 사람 검토 짜임 A·B를 보일 규칙 > 모델 묶음(docs/evaluation.md 9절의 첫 두 줄)
CASCADE_PAIR = "normalized>jev:two_lines"
CASCADE_SHAPES = (("A", "rule_then_model_on_unknown"), ("B", "rule_and_model_human_on_split"))
# 경계값 슬라이더: 0부터 1까지 0.05 간격. 값마다 모델 답을 다시 정하고 짜임 B(규칙 = 아래 규칙)를 다시 센다.
SWEEP_STEPS = 20
SWEEP_RULE = "normalized"
RECORD_KEYS = ("equipment_id", "symptom", "action", "part_id", "performed_date")
OVERALL_KEYS = ("wrong_total", "caught", "missed", "unknown_on_wrong", "recall",
                "correct_total", "false_alarm", "unknown_on_correct", "false_alarm_rate")
CASCADE_KEYS = ("model_asked", "human_review", "missed_wrong", "false_alarm",
                "ambiguous_closed_without_human", "model_cost_micro_usd")
KIND_LABELS = {
    "none": "맞는 문구",
    "date_off_by_one": "하루 밀린 정비 날짜",
    "id_one_char": "한 글자 다른 장비 번호",
    "ticket_date_vs_local_date": "티켓 번호 날짜를 정비 날짜로 씀",
    "other_case_action_copied": "다른 건의 조치·부품을 옮겨 씀",
    "repair_trace_ignored": "정비 장부의 같은 날 교체를 빠뜨림",
    "unsupported_addition": "원문에 없는 조치를 덧붙임",
    "partially_true": "재발이 다른 로봇 티켓 본문에 적힘",
    "recurrence_missed_paraphrase": "다른 낱말로 적힌 재발을 놓침",
    "batch_verdict_leak": "묶음 확인 결과를 옮겨 재발을 놓침",
    "same_event_split": "한 사건을 재발로 셈",
    "status_title_mismatch": "티켓 칸과 인수인계 글이 어긋남(인수인계 글을 따름)",
    "activity_log_missed": "활동 기록의 교체 필요를 놓침",
    "same_event_unclear": "애매: 몇 분 뒤 다른 발생 시각, 같은 원인을 다른 낱말로 씀",
    "source_conflict": "애매: 요약 칸과 상세 칸이 다름",
    "window_boundary": "애매: 감시 기간 마지막 날 밤 재발",
}


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _eval_cases():
    lines = (EVALSET_DIR / "cases.jsonl").read_text(encoding="utf-8").splitlines()
    cases = [json.loads(line) for line in lines if line.strip()]
    return [c for c in cases if c["split"] == EVAL_SPLIT]


def pick_samples(cases):
    """종류마다 번호가 앞선 SAMPLES_PER_KIND건. 종류 차례는 KIND_LABELS 차례."""
    unnamed = {c["kind"] for c in cases} - set(KIND_LABELS)
    if unnamed:
        raise ValueError(f"이름 없는 종류: {sorted(unnamed)}")
    picked = []
    for kind in KIND_LABELS:
        same = sorted((c for c in cases if c["kind"] == kind), key=lambda c: c["case_id"])
        picked += same[:SAMPLES_PER_KIND]
    return picked


def _answers(samples, threshold):
    """판정기 이름 → {건 번호: {"prediction", "detail"}}."""
    out = {}
    for name in RULE_JUDGES:
        rows = _read_json(EVALSET_DIR / f"results_{name}.json")["cases"]
        out[name] = {c["case_id"]: {"prediction": rows[c["case_id"]]["prediction"],
                                    "detail": ", ".join(rows[c["case_id"]]["reasons"])} for c in samples}
    for model, mode in MODEL_JUDGES:
        rows = _read_json(EVALSET_DIR / f"results_{model}.json")["modes"][mode]["cases"]
        nouls = {c["case_id"]: rows[c["case_id"]]["noul"] for c in samples}
        preds = noul_to_preds(samples, nouls, threshold)
        out[f"{model}:{mode}"] = {cid: {"prediction": preds[cid], "detail": f"noul {nouls[cid]}"}
                                  for cid in preds}
    return out


def _sample_row(case, answers):
    return {"case_id": case["case_id"], "kind": case["kind"], "truth": case["truth"],
            "note": case["note"], "text": case["text"],
            "record": [case["record"][key] for key in RECORD_KEYS],
            "answers": [{"judge": name, **answers[name][case["case_id"]]} for name in JUDGE_ORDER]}


def _judge_row(name, overall):
    """보이는 비율은 여기서 건수로 한 번만 반올림한다. 페이지 JS는 글자를 그대로 보인다."""
    row = {"name": name, **{k: overall[k] for k in OVERALL_KEYS}}
    row["recall_text"] = percent_text(overall["caught"], overall["wrong_total"])
    row["false_alarm_rate_text"] = percent_text(overall["false_alarm"], overall["correct_total"])
    return row


def threshold_sweep(cases):
    """경계값마다 모델 판정기별 잡은·잘못 잡은 건수와 짜임 B의 사람 검토·놓친 틀림(결과 파일의 건별 noul로 셈)."""
    rules = {cid: row["prediction"] for cid, row in
             _read_json(EVALSET_DIR / f"results_{SWEEP_RULE}.json")["cases"].items()}
    thresholds = [round(i / SWEEP_STEPS, 2) for i in range(SWEEP_STEPS + 1)]
    judges = {}
    for model, mode in MODEL_JUDGES:
        rows = _read_json(EVALSET_DIR / f"results_{model}.json")["modes"][mode]["cases"]
        nouls = {c["case_id"]: rows[c["case_id"]]["noul"] for c in cases}
        points = []
        for threshold in thresholds:
            preds = noul_to_preds(cases, nouls, threshold)
            r, b = rates(cases, preds), cascade(cases, rules, preds, ask_all=True)
            points.append({"caught": r["caught"], "false_alarm": r["false_alarm"],
                           "recall_text": percent_text(r["caught"], r["wrong_total"]),
                           "false_alarm_rate_text": percent_text(r["false_alarm"], r["correct_total"]),
                           "human_review": b["human_review"], "missed_wrong": b["missed_wrong"]})
        judges[f"{model}:{mode}"] = points
    return {"rule": SWEEP_RULE, "thresholds": thresholds, "judges": judges}


def eval_page_data():
    summary = _read_json(EVALSET_DIR / "summary.json")
    cases = _eval_cases()
    samples = pick_samples(cases)
    answers = _answers(samples, summary["threshold"])
    cascade = summary["cascade"][CASCADE_PAIR]
    return {
        "cases": summary["cases"], "truth": summary["truth"], "threshold": summary["threshold"],
        "judges": [_judge_row(name, summary["judges"][name]["overall"]) for name in JUDGE_ORDER],
        "cascade_pair": CASCADE_PAIR,
        "shapes": [{"id": label, **{k: cascade[shape][k] for k in CASCADE_KEYS}}
                   for label, shape in CASCADE_SHAPES],
        "samples_per_kind": SAMPLES_PER_KIND,
        "kinds": [{"kind": kind, "label": label, "count": sum(c["kind"] == kind for c in cases)}
                  for kind, label in KIND_LABELS.items()],
        "record_keys": list(RECORD_KEYS),
        "samples": [_sample_row(case, answers) for case in samples],
        "sweep": threshold_sweep(cases),
    }
