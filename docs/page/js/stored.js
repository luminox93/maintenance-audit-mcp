// 저장된 결과 보기: 페이지 안에 넣은 두 분야의 demo_results.json을 그린다. Pyodide 없이도 바로 읽힌다.
(function (D) {
  "use strict";

  // 두 분야가 같은 틀로 짜여 있음을 보이는 대응 표. 두 열 모두 저장소에 있는 실제 코드다.
  var PAIR_ROWS = [
    ["장비", "상품"],
    ["정비 요청", "검수 요청"],
    ["정비 기록·정정(고치지 않고 정정 행을 더함)", "검수 기록·정정(고치지 않고 정정 행을 더함)"],
    ["정비 시트 ↔ 정비 요청 어긋남 4종", "운영 시트 ↔ 검수 요청 어긋남 4종"],
    ["부품 신청 대기 날 수", "보완 서류 대기 날 수"],
    ["같은 장비·같은 증상 재발", "같은 공급사·같은 반려 사유 반복"],
    ["닫는 문구 초안", "승인·반려 사유 문구 초안"],
    ["판정: 닫음·보류", "판정: 승인·반려·보류"],
    ["독립 검사: 문구의 장비·증상·조치·부품·날짜를 원자료와 대조",
     "독립 검사: 문구의 상품·품목군·결정·사유·서류를 상품·규칙표·서류 원자료와 대조"],
    ["사후 검사: 실행 뒤 저장된 값을 다시 읽음", "사후 검사: 실행 뒤 저장된 값을 다시 읽음"],
    ["읽기 전용 MCP 도구 6개", "읽기 전용 MCP 도구 6개(같은 서버)"]
  ];

  // data-bind="경로" 는 정비 기록, data-bind="listing:경로" 는 상품 정보 검수 결과 요약에서 읽는다.
  function bindNumbers() {
    document.querySelectorAll("[data-bind]").forEach(function (node) {
      var spec = node.getAttribute("data-bind").split(":");
      var data = D.domainData(spec.length > 1 ? spec[0] : "maintenance");
      var value = D.pick(data, spec[spec.length - 1]);
      node.textContent = value === undefined ? "?" : String(value);
    });
  }

  D.callText = function (tool, params) {
    var args = Object.keys(params).map(function (k) { return k + "=" + JSON.stringify(params[k]); });
    return tool + "(" + args.join(", ") + ")";
  };

  function renderAnswer(q) {
    var box = D.byId("answer");
    box.textContent = "";
    box.appendChild(D.el("h3", "", q.question));
    var call = D.el("div", "call");
    call.appendChild(D.el("p", "call-label", "MCP 도구 호출"));
    call.appendChild(D.codeBlock(D.callText(q.tool, q.params)));
    box.appendChild(call);
    box.appendChild(D.el("p", "count", "결과 " + q.result.count + "행"));
    if (q.result.rows.length) box.appendChild(D.objectTable(q.id + " 결과 표", q.result.rows));
  }

  function renderQuestions(data) {
    var list = D.byId("question-list");
    list.textContent = "";
    var initial = (location.hash || "").replace("#", "");
    if (!data.questions.some(function (q) { return q.id === initial; })) initial = data.questions[0].id;
    data.questions.forEach(function (q) {
      var label = D.el("label", "choice");
      var input = D.el("input");
      input.type = "radio";
      input.name = "question";
      input.value = q.id;
      input.checked = q.id === initial;
      input.addEventListener("change", function () { renderAnswer(q); });
      label.appendChild(input);
      label.appendChild(D.el("span", "qid", q.id));
      label.appendChild(D.el("span", "qtext", q.question));
      list.appendChild(label);
      if (input.checked) renderAnswer(q);
    });
  }

  function flowItem(step, text) {
    var li = D.el("li");
    li.appendChild(D.el("span", "step", step));
    li.appendChild(document.createTextNode(" — " + text));
    return li;
  }

  D.stateCell = function (n) {
    return { text: String(n), cls: "num dot " + (n === 0 ? "ok" : "bad") };
  };

  // 저장된 요약과 브라우저 실행 요약이 같은 꼴이라 둘 다 이 함수로 그린다.
  D.renderPipelineSummary = function (p, ids) {
    var cfg = D.current();
    var words = cfg.pipeline;
    var flow = D.byId(ids.flow);
    flow.textContent = "";
    flow.appendChild(flowItem("초안", words.draftWord + " " + p.drafts + "건"));
    flow.appendChild(flowItem("판정", words.judgeText(p.judge)));
    flow.appendChild(flowItem("독립 검사", words.checkSubject + " " + (p.check.passed + p.check.failed) +
      "건 중 통과 " + p.check.passed + "건, 걸림 " + p.check.failed + "건"));
    flow.appendChild(flowItem("실행", "통과한 " + p.executed + "건만 " + words.executeText));
    flow.appendChild(flowItem("사후 검사", "실행 뒤 저장된 값을 다시 읽어 틀린 실행 " + p.post_check.wrong_executions + "건"));

    D.buildTable(D.byId(ids.compare),
      [{ label: "방식" }, { label: "실행 건수" }, { label: "틀린 실행 건수" }],
      [[{ text: "검사 없이 실행" }, { text: String(p.without_check.executed), cls: "num" }, D.stateCell(p.without_check.wrong_executions)],
       [{ text: "독립 검사 뒤 실행" }, { text: String(p.executed), cls: "num" }, D.stateCell(p.post_check.wrong_executions)]]);

    if (!ids.failures) return;
    var kinds = Object.keys(p.check.failures_by_kind);
    D.buildTable(D.byId(ids.failures),
      [{ label: "틀린 곳" }, { label: "종류 코드" }, { label: "걸린 건수" }],
      kinds.map(function (k) {
        return [{ text: cfg.failureLabels[k] || k }, { text: k }, { text: String(p.check.failures_by_kind[k]), cls: "num" }];
      }));
  };

  function renderPairs() {
    D.buildTable(D.byId("pair-table"),
      [{ label: "정비 기록" }, { label: "상품 정보 검수" }],
      PAIR_ROWS.map(function (r) { return [{ text: r[0], cls: "wrap" }, { text: r[1], cls: "wrap" }]; }));
  }

  function renderDomain() {
    var data = D.domainData();
    renderQuestions(data);
    D.renderPipelineSummary(data.pipeline,
      { flow: "pipeline-flow", compare: "pipeline-compare", failures: "pipeline-failures" });
  }

  D.initStored = function () {
    bindNumbers();
    renderPairs();
    D.onDomain(renderDomain);
  };
})(Demo);
