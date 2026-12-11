// 대량 가짜 자료 평가: summary.json에서 뽑아 넣은 값(eval-data)을 그대로 보인다.
// 판정기 답은 만들기 스크립트가 Python으로 정했다. 여기서는 판정하지 않고 보이기만 한다.
(function (D) {
  "use strict";

  var ANSWER = { correct: "맞음", wrong: "틀림", unknown: "판단 못 함" };
  var TRUTH = { correct: "맞음", wrong: "틀림", ambiguous: "애매" };
  var RECORD_LABELS = ["장비", "증상", "조치", "부품", "정비 날짜"];

  function percent(value) { return (value * 100).toFixed(1) + "%"; }
  function count(n) { return n.toLocaleString("ko-KR"); }
  function dollars(micro) { return "$" + (micro / 1e6).toFixed(4); }
  function judge(data, name) { return data.judges.filter(function (j) { return j.name === name; })[0]; }

  function renderFacts(data) {
    var norm = judge(data, "normalized"), jb = judge(data, "jev:baseline"), jt = judge(data, "jev:two_lines");
    var b = data.shapes.filter(function (s) { return s.id === "B"; })[0];
    var box = D.byId("eval-facts");
    box.textContent = "";
    box.appendChild(D.el("li", "", "평가용 " + count(data.cases) + "건(맞음 " + count(data.truth.correct) + ", 틀림 " +
      count(data.truth.wrong) + ", 애매 " + count(data.truth.ambiguous) + ")에서 혼자 충분한 판정기는 없었다."));
    box.appendChild(D.el("li", "", "질문 꼴이 모델보다 성적을 더 바꿨다: 같은 Jev가 기본 질문에서 틀린 문구 " +
      percent(jb.recall) + ", 두 줄 질문에서 " + percent(jt.recall) + "를 잡았다. 두 줄 질문은 맞는 문구 " +
      percent(jt.false_alarm_rate) + "도 틀렸다고 했다."));
    box.appendChild(D.el("li", "", "정규화 규칙은 맞는 문구를 틀렸다고 한 것이 " + norm.false_alarm + "건이지만 틀린 문구 " +
      count(norm.missed) + "건을 “맞음”으로 통과시켰다. 둘을 함께 돌리고 갈린 건만 사람이 보면(짜임 B) 놓친 틀림은 " +
      count(norm.wrong_total) + "건 중 " + b.missed_wrong + "건, 사람 검토는 " + count(b.human_review) + "건이다."));
  }

  function renderJudges(data) {
    D.byId("eval-count").textContent = count(data.cases);
    D.buildTable(D.byId("eval-judges"),
      [{ label: "판정기" }, { label: "잡은 비율(틀린 문구)" }, { label: "잘못 잡은 비율(맞는 문구)" },
       { label: "판단 못 함(틀림/맞음 건)" }],
      data.judges.map(function (j) {
        return [{ text: j.name }, { text: percent(j.recall) + " (" + j.caught + "/" + j.wrong_total + ")", cls: "num" },
          { text: percent(j.false_alarm_rate) + " (" + j.false_alarm + "/" + j.correct_total + ")", cls: "num" },
          { text: j.unknown_on_wrong + "/" + j.unknown_on_correct, cls: "num" }];
      }));
  }

  function renderShapes(data) {
    D.byId("eval-pair").textContent = data.cascade_pair;
    D.buildTable(D.byId("eval-shapes"),
      [{ label: "짜임" }, { label: "모델에 물은 건" }, { label: "사람 검토" }, { label: "놓친 틀림" },
       { label: "잘못 잡음" }, { label: "사람 없이 닫힌 애매" }, { label: "모델 비용" }],
      data.shapes.map(function (s) {
        return [{ text: s.id }, { text: count(s.model_asked), cls: "num" }, { text: count(s.human_review), cls: "num" },
          { text: String(s.missed_wrong), cls: "num" }, { text: String(s.false_alarm), cls: "num" },
          { text: String(s.ambiguous_closed_without_human), cls: "num" }, { text: dollars(s.model_cost_micro_usd), cls: "num" }];
      }));
  }

  function renderSample(sample) {
    var item = D.el("article", "eval-sample");
    item.setAttribute("data-case", sample.case_id);
    item.appendChild(D.el("h4", "", sample.case_id));
    item.appendChild(D.el("p", "eval-text", sample.text));
    item.appendChild(D.el("p", "", "정답: " + TRUTH[sample.truth] + " — " + sample.note));
    var record = D.el("table");
    D.buildTable(record, RECORD_LABELS.map(function (l) { return { label: l }; }),
      [sample.record.map(function (v) { return { text: v === null ? "없음" : v }; })]);
    var recordBox = D.el("div", "scroll");
    recordBox.appendChild(record);
    item.appendChild(D.el("p", "call-label", "티켓 칸(원자료)"));
    item.appendChild(recordBox);
    var answers = D.el("table");
    D.buildTable(answers, [{ label: "판정기" }, { label: "답" }, { label: "근거" }],
      sample.answers.map(function (a) {
        var hit = sample.truth === "ambiguous" ? "" : (a.prediction === sample.truth ? "dot ok" : "dot bad");
        return [{ text: a.judge }, { text: ANSWER[a.prediction], cls: hit }, { text: a.detail || "—" }];
      }));
    var answerBox = D.el("div", "scroll");
    answerBox.appendChild(answers);
    item.appendChild(answerBox);
    return item;
  }

  function showKind(data, kind) {
    var box = D.byId("eval-samples");
    box.textContent = "";
    data.samples.filter(function (s) { return s.kind === kind; })
      .forEach(function (s) { box.appendChild(renderSample(s)); });
  }

  D.initEvalSection = function () {
    var data = JSON.parse(D.byId("eval-data").textContent);
    renderFacts(data);
    renderJudges(data);
    renderShapes(data);
    D.byId("eval-per-kind").textContent = String(data.samples_per_kind);
    var select = D.byId("eval-kind");
    data.kinds.forEach(function (k) {
      var option = D.el("option", "", k.label + " (평가용 " + count(k.count) + "건)");
      option.value = k.kind;
      select.appendChild(option);
    });
    select.addEventListener("change", function () { showKind(data, select.value); });
    showKind(data, select.value);
  };
})(Demo);
