// 저장된 결과 보기: 페이지 안에 넣은 demo_results.json을 그린다. Pyodide 없이도 바로 읽힌다.
(function (D) {
  "use strict";

  var TRANSFER_ROWS = [
    ["장비", "상품"],
    ["정비 요청", "상품 등록·검수 요청"],
    ["정비 기록(고치지 않고 정정 행을 더함)", "검수 이력(고치지 않고 정정 행을 더함)"],
    ["정비 시트와 정비 요청 어긋남 찾기", "운영 시트와 등록 시스템 값 어긋남 찾기"],
    ["부품 신청 대기 날 수", "보완 자료 요청 대기 날 수"],
    ["같은 증상 재발 찾기", "같은 상품·같은 반려 사유 반복 찾기"],
    ["닫는 문구 초안", "승인·반려 사유 문구 초안"],
    ["판정(닫음·보류)", "판정(승인·반려·보류)"],
    ["독립 검사: 문구 속 날짜·장비·부품·증상·조치를 원자료와 대조",
     "독립 검사: 문구 속 상품 이름·속성·표시 문구를 상품 원자료와 대조"],
    ["사후 검사: 실행 뒤 저장된 값을 다시 읽음", "사후 검사: 등록 뒤 저장된 값을 다시 읽음"],
    ["읽기 전용 MCP 도구", "검수 담당자가 묻는 읽기 전용 MCP 도구"]
  ];

  function bindNumbers(data) {
    document.querySelectorAll("[data-bind]").forEach(function (node) {
      var value = D.pick(data, node.getAttribute("data-bind"));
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
    var flow = D.byId(ids.flow);
    flow.textContent = "";
    flow.appendChild(flowItem("초안", "닫는 문구 초안 " + p.drafts + "건"));
    flow.appendChild(flowItem("판정", "닫음 " + p.judge.close + "건, 보류 " + p.judge.hold + "건(보류는 실행 대상에서 빠짐)"));
    flow.appendChild(flowItem("독립 검사", "닫음 판정 " + (p.check.passed + p.check.failed) + "건 중 통과 " + p.check.passed + "건, 걸림 " + p.check.failed + "건"));
    flow.appendChild(flowItem("실행", "통과한 " + p.executed + "건만 복사본 데이터베이스에서 닫음"));
    flow.appendChild(flowItem("사후 검사", "실행 뒤 저장된 값을 다시 읽어 틀린 실행 " + p.post_check.wrong_executions + "건"));

    D.buildTable(D.byId(ids.compare),
      [{ label: "방식" }, { label: "실행 건수" }, { label: "틀린 실행 건수" }],
      [[{ text: "검사 없이 실행" }, { text: String(p.without_check.executed), cls: "num" }, D.stateCell(p.without_check.wrong_executions)],
       [{ text: "독립 검사 뒤 실행" }, { text: String(p.executed), cls: "num" }, D.stateCell(p.post_check.wrong_executions)]]);

    if (!ids.failures) return;
    var kinds = Object.keys(p.check.failures_by_kind);
    D.buildTable(D.byId(ids.failures),
      [{ label: "틀린 칸" }, { label: "종류 코드" }, { label: "걸린 건수" }],
      kinds.map(function (k) {
        return [{ text: D.FAILURE_LABELS[k] || k }, { text: k }, { text: String(p.check.failures_by_kind[k]), cls: "num" }];
      }));
  };

  function renderTransfer() {
    D.buildTable(D.byId("transfer-table"),
      [{ label: "정비 기록 감사 저장소" }, { label: "상품 정보 검수(추정)" }],
      TRANSFER_ROWS.map(function (r) { return [{ text: r[0], cls: "wrap" }, { text: r[1], cls: "wrap" }]; }));
  }

  D.initStored = function () {
    var data = JSON.parse(D.byId("demo-data").textContent);
    D.stored = data;
    bindNumbers(data);
    renderQuestions(data);
    D.renderPipelineSummary(data.pipeline,
      { flow: "pipeline-flow", compare: "pipeline-compare", failures: "pipeline-failures" });
    renderTransfer();
    return data;
  };
})(Demo);
