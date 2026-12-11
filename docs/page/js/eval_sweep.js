// 평가 탭 경계값 슬라이더: 경계값을 움직이면 잡은 비율·잘못 잡은 비율·짜임 B 사람 검토가 바뀐다.
// 값은 만들기 스크립트가 결과 파일의 건별 모델 값으로 경계값마다 미리 센 표(eval-data의 sweep)에서 읽는다.
(function (D) {
  "use strict";

  function point(data) {
    var sweep = data.sweep;
    var at = Number(D.byId("sweep-threshold").value);
    var index = sweep.thresholds.indexOf(Math.round(at * 100) / 100);
    return { threshold: sweep.thresholds[index], values: sweep.judges[D.byId("sweep-judge").value][index] };
  }

  function show(data) {
    var p = point(data);
    var out = D.byId("sweep-out");
    out.textContent = "";
    [["경계값", p.threshold.toFixed(2)],
     ["잡은 비율(틀린 문구 " + data.truth.wrong + "건)", p.values.recall_text + " (" + p.values.caught + "건)"],
     ["잘못 잡은 비율(맞는 문구 " + data.truth.correct + "건)", p.values.false_alarm_rate_text + " (" + p.values.false_alarm + "건)"],
     ["짜임 B 사람 검토", p.values.human_review + "건"],
     ["짜임 B 놓친 틀림", p.values.missed_wrong + "건"]].forEach(function (pair, i) {
      out.appendChild(D.el("dt", "", pair[0]));
      var dd = D.el("dd", "", pair[1]);
      dd.setAttribute("data-out", ["threshold", "recall", "false_alarm", "human_review", "missed_wrong"][i]);
      out.appendChild(dd);
    });
  }

  D.initEvalSweep = function () {
    var data = D.block("eval-data");
    var select = D.byId("sweep-judge");
    Object.keys(data.sweep.judges).forEach(function (name) {
      var option = D.el("option", "", name);
      option.value = name;
      select.appendChild(option);
    });
    select.value = data.cascade_pair.split(">")[1];
    var range = D.byId("sweep-threshold");
    range.value = String(data.threshold);
    D.byId("sweep-note").textContent = "경계값 " + data.sweep.thresholds.length + "개(0~1, 0.05 간격)마다 값을 만들기 스크립트가 " +
      "결과 파일의 건별 모델 값으로 미리 셌다. 짜임 B의 규칙은 " + data.sweep.rule + "이다.";
    select.addEventListener("change", function () { show(data); });
    range.addEventListener("input", function () { show(data); });
    show(data);
  };
})(Demo);
