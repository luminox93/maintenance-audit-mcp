"""성적 계산 함수를 손으로 센 작은 묶음과 대조한다."""

from maintenance_audit.evalset import metrics

# 맞음 4, 틀림 4, 애매 2
CASES = [{"case_id": f"c{i}", "truth": t, "kind": k, "variant": "v", "form": "f", "difficulty": "d"}
         for i, (t, k) in enumerate([("correct", "none")] * 4 + [("wrong", "a"), ("wrong", "a"),
                                    ("wrong", "b"), ("wrong", "b")] + [("ambiguous", "x")] * 2)]
RULE = dict(zip([f"c{i}" for i in range(10)],
                ["correct", "correct", "wrong", "unknown",      # 맞음: 잘못 잡음 1, 판단 못 함 1
                 "wrong", "unknown", "correct", "wrong",        # 틀림: 잡음 2, 판단 못 함 1, 놓침 1
                 "correct", "unknown"]))
NOUL = {"c0": 0.9, "c1": 0.2, "c2": 0.95, "c3": 0.6, "c4": 0.1, "c5": 0.4, "c6": 0.55, "c7": None,
        "c8": 0.3, "c9": 0.8}


def test_rates_hand_counted():
    r = metrics.rates(CASES, RULE)
    assert (r["caught"], r["unknown_on_wrong"], r["missed"]) == (2, 1, 1)
    assert (r["false_alarm"], r["unknown_on_correct"]) == (1, 1)
    assert r["recall"] == 0.5 and r["blocked"] == 0.75
    assert r["false_alarm_rate"] == 0.25 and r["precision"] == 2 / 3


def test_confusion_and_ambiguous():
    table = metrics.confusion(CASES, RULE)
    assert table["correct"] == {"correct": 2, "wrong": 1, "unknown": 1}
    assert table["wrong"] == {"correct": 1, "wrong": 2, "unknown": 1}
    assert metrics.ambiguous_counts(CASES, RULE) == {"correct": 1, "wrong": 0, "unknown": 1}


def test_by_axis_splits_kinds():
    by_kind = metrics.by_axis(CASES, RULE, "kind")
    assert by_kind["a"]["caught"] == 1 and by_kind["a"]["unknown_on_wrong"] == 1
    assert by_kind["b"]["caught"] == 1 and by_kind["b"]["missed"] == 1
    assert by_kind["none"]["false_alarm"] == 1


def test_noul_threshold_and_missing_answer():
    preds = metrics.noul_to_preds(CASES, NOUL, 0.5)
    assert [preds[f"c{i}"] for i in range(8)] == ["correct", "wrong", "correct", "correct",
                                                  "wrong", "wrong", "correct", "unknown"]


def test_calibration_bins():
    bins = {b["low"]: b for b in metrics.calibration(CASES, NOUL)}
    assert bins[0.9]["n"] == 2 and bins[0.9]["actually_correct"] == 2   # c0, c2
    assert bins[0.5]["n"] == 1 and bins[0.5]["actually_correct"] == 0   # c6
    assert bins[0.3]["n"] == 0                                          # c8은 애매라 뺌
    assert sum(b["n"] for b in bins.values()) == 7                      # c7 응답 없음


def test_bin_index_keeps_written_decimal():
    # 셋째 자리로 먼저 반올림하던 결함: 0.1997이 0.2~0.3, 0.8999가 0.9~1.0으로 갔다
    assert [metrics._bin_index(v, 10) for v in (0.1997, 0.8999, 0.6, 0.7, 1.0)] == [1, 8, 6, 7, 9]


def test_percent_text_rounds_once_from_counts():
    # 소수 넷째 자리로 먼저 자르면 217/643이 0.3375 → 33.8%가 되던 결함
    assert [metrics.percent_text(p, w) for p, w in ((217, 643), (4, 131), (1, 16), (0, 5))] == \
        ["33.7%", "3.1%", "6.3%", "0.0%"]


def test_threshold_sweep_moves_both_rates():
    rows = {r["threshold"]: r for r in metrics.threshold_sweep(CASES, NOUL)}
    assert rows[0.5]["recall"] == 0.5 and rows[0.5]["false_alarm_rate"] == 0.25
    assert rows[0.9]["recall"] == 0.75 and rows[0.9]["false_alarm_rate"] == 0.5


def test_disagreements_count_who_was_right():
    model = metrics.noul_to_preds(CASES, NOUL, 0.5)
    d = metrics.disagreements(CASES, RULE, model)
    # 둘 다 판단: c0 c1 c2 c4 c6 c8 → 갈림 c1(규칙 맞음) c2(모델 맞음) c8(애매)
    assert d == {"both_judged": 6, "disagree": 3, "rule_right": 1, "model_right": 1, "ambiguous": 1}


def test_cascade_two_shapes():
    model = metrics.noul_to_preds(CASES, NOUL, 0.5)
    only_unknown = metrics.cascade(CASES, RULE, model, ask_all=False)
    # 규칙 unknown: c3(모델 맞음 판정), c5(모델 틀림), c9(모델 맞음 → 애매 닫힘)
    assert only_unknown["model_asked"] == 3 and only_unknown["human_review"] == 0
    assert only_unknown["missed_wrong"] == 1 and only_unknown["false_alarm"] == 1
    assert only_unknown["ambiguous_closed_without_human"] == 2
    ask_all = metrics.cascade(CASES, RULE, model, ask_all=True)
    # 갈려서 사람: c1 c2 c8. c7은 모델 응답 없음이라 규칙 판정 그대로
    assert ask_all["model_asked"] == 10 and ask_all["human_review"] == 3
    assert ask_all["missed_wrong"] == 1 and ask_all["false_alarm"] == 0
    assert ask_all["ambiguous_closed_without_human"] == 1
