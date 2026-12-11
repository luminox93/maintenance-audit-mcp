// 두 번째 판정기: 로컬 모델 서버로 실제로 돌린 결과(second_opinion_results.json)를 그대로 보인다.
// 결과 파일의 값만 옮긴다. 수치는 건별 값에서 센다.
(function (D) {
  "use strict";

  function answer(correct) { return correct ? "맞음" : "틀림"; }

  function ruleText(d) {
    return d.rule_correct ? "맞음" : "틀림(" + d.rule_failures.join(", ") + ")";
  }

  function count(drafts, test) { return drafts.filter(test).length; }

  function missed(drafts) {
    return count(drafts, function (d) { return !d.rule_correct && d.model_says_correct; });
  }

  function falseAlarm(drafts) {
    return count(drafts, function (d) { return d.rule_correct && !d.model_says_correct; });
  }

  function renderSummary(data, base) {
    var s = data.server;
    var wrong = count(base.drafts, function (d) { return !d.rule_correct; });
    var box = D.byId("opinion-summary");
    box.textContent = "";
    box.appendChild(D.el("li", "", "로컬 모델 서버 " + s.package + " " + s.package_version + "(응답 모델 이름 " +
      s.response_model + ")에 닫는 문구 초안 " + base.drafts.length + "건을 실제로 물었다. 건마다 " +
      data.conditions.repeats + "번 물었고, 값이 흔들린 건은 " + base.summary.unstable + "건이다."));
    box.appendChild(D.el("li", "", "기본 질문에서 작은 로컬 모델은 규칙 검사가 잡은 틀린 문구 " + wrong + "건 중 " +
      missed(base.drafts) + "건을 놓쳤다(“맞음”이라고 답함). 규칙 검사와 같은 답은 " +
      base.summary.agree_with_rule + "건, 갈린 답은 " + base.summary.disagree_with_rule + "건이다."));
    box.appendChild(D.el("li", "", "그래서 실행 여부는 규칙 검사가 정한다. 모델 값은 규칙 검사와 갈릴 때 사람 확인 표시를 붙이는 데만 쓴다."));
  }

  function renderCases(base, threshold) {
    D.buildTable(D.byId("opinion-cases"),
      [{ label: "정비 요청 번호" }, { label: "판정" }, { label: "규칙 검사" },
       { label: "모델 값", key: "noul" }, { label: "모델 답(" + threshold + " 이상 = 맞음)" }, { label: "갈림" }],
      base.drafts.map(function (d) {
        return [{ text: d.request_id }, { text: d.judge_verdict }, { text: ruleText(d), cls: d.rule_correct ? "" : "bad" },
          { text: d.noul.toFixed(4), cls: "num" }, { text: answer(d.model_says_correct) },
          { text: d.agrees_with_rule ? "같음" : "갈림", cls: "dot " + (d.agrees_with_rule ? "ok" : "bad") }];
      }));
  }

  function renderAttempts(attempts) {
    D.buildTable(D.byId("opinion-attempts"),
      [{ label: "질문 시도", key: "id" }, { label: "바꾼 것" }, { label: "규칙과 같음" }, { label: "갈림" },
       { label: "틀린 문구를 놓침" }, { label: "맞는 문구를 틀림으로" }],
      attempts.map(function (a) {
        return [{ text: a.id }, { text: a.description, cls: "wrap" },
          { text: String(a.summary.agree_with_rule), cls: "num" },
          { text: String(a.summary.disagree_with_rule), cls: "num" },
          { text: String(missed(a.drafts)), cls: "num" }, { text: String(falseAlarm(a.drafts)), cls: "num" }];
      }));
  }

  function renderJev(jev) {
    var parts = jev.attempts.map(function (a) { return a.id + " 규칙과 같음 " + a.agree_with_rule; });
    var allAgree = jev.attempts.every(function (a) { return a.disagree_with_rule === 0; });
    D.byId("opinion-jev-text").textContent = "같은 초안 " + jev.drafts + "건을 유료 모델 Jev(" + jev.request_model +
      ", OpenRouter)에 같은 시도 다섯 가지로 물었다: " + parts.join(", ") + "." +
      (allAgree ? " 모든 시도에서 Jev 답이 규칙 검사와 같았다(틀린 문구를 놓친 건 0)." : "");
  }

  D.initSecondOpinion = function () {
    var data = JSON.parse(D.byId("second-opinion-data").textContent);
    var base = data.attempts.filter(function (a) { return a.id === "baseline"; })[0];
    renderSummary(data, base);
    renderCases(base, data.conditions.yes_threshold);
    renderAttempts(data.attempts);
    renderJev(JSON.parse(D.byId("second-opinion-jev").textContent));
  };
})(Demo);
