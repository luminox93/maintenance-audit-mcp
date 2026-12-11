(function () {
  "use strict";

  var COLUMN_LABELS = {
    request_id: "정비 요청 번호", opened_at: "요청 일시", symptom: "증상", status: "상태",
    performed_at: "정비 일시", action: "조치", part_id: "부품 번호", closed_at: "닫은 일시",
    part_name: "부품 이름", location: "위치", equipment_id: "장비 번호", moved_at: "이동 일시",
    has_draft: "닫는 문구 초안", first_request_id: "앞 정비 요청 번호",
    next_request_id: "다음 정비 요청 번호", first_performed_at: "앞 정비 일시",
    next_opened_at: "다음 요청 일시", gap_days: "간격(일)", kind: "어긋남 종류",
    row_no: "정비 시트 행 번호", sheet_value: "정비 시트 값", request_value: "정비 요청 값",
    request_no: "부품 신청 번호", requested_at: "신청 일시", waiting_days: "기다린 날 수"
  };
  var VALUE_LABELS = {
    closed: "닫힘", shipped: "보냄", requested: "신청함",
    equipment_mismatch: "장비 번호 다름", missing_in_sheet: "정비 시트에 없음",
    status_mismatch: "상태 다름", unknown_request: "없는 정비 요청 번호"
  };
  var FAILURE_LABELS = {
    wrong_date: "날짜", wrong_action: "조치", wrong_equipment: "장비 번호",
    wrong_part: "부품 번호", wrong_symptom: "증상"
  };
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

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = String(text);
    return node;
  }

  function pick(data, path) {
    return path.split(".").reduce(function (obj, key) { return obj == null ? obj : obj[key]; }, data);
  }

  function formatValue(value) {
    if (value === null || value === undefined) return { text: "—", cls: "empty" };
    if (typeof value === "boolean") return { text: value ? "있음" : "없음", cls: value ? "" : "empty" };
    if (typeof value === "number") return { text: String(value), cls: "num" };
    var text = String(value);
    if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$/.test(text)) return { text: text.replace("T", " "), cls: "" };
    if (VALUE_LABELS[text]) return { text: VALUE_LABELS[text] + " (" + text + ")", cls: "" };
    return { text: text, cls: "" };
  }

  function headerCell(label, key) {
    var th = el("th", "", label);
    if (key) th.appendChild(el("span", "key", key));
    th.scope = "col";
    return th;
  }

  function buildTable(table, columns, rows) {
    table.textContent = "";
    var head = table.createTHead().insertRow();
    columns.forEach(function (c) { head.appendChild(headerCell(c.label, c.key)); });
    var body = table.createTBody();
    rows.forEach(function (row) {
      var tr = body.insertRow();
      row.forEach(function (cell) {
        var td = el("td", cell.cls || "", cell.text);
        tr.appendChild(td);
      });
    });
  }

  function bindNumbers(data) {
    document.querySelectorAll("[data-bind]").forEach(function (node) {
      var value = pick(data, node.getAttribute("data-bind"));
      node.textContent = value === undefined ? "?" : String(value);
    });
  }

  function callText(q) {
    var args = Object.keys(q.params).map(function (k) { return k + "=" + JSON.stringify(q.params[k]); });
    return q.tool + "(" + args.join(", ") + ")";
  }

  function renderAnswer(q) {
    var box = document.getElementById("answer");
    box.textContent = "";
    box.appendChild(el("h3", "", q.question));
    var call = el("div", "call");
    call.appendChild(el("p", "call-label", "MCP 도구 호출"));
    var pre = el("pre");
    pre.appendChild(el("code", "", callText(q)));
    call.appendChild(pre);
    box.appendChild(call);
    var rows = q.result.rows;
    box.appendChild(el("p", "count", "결과 " + q.result.count + "행"));
    if (!rows.length) return;
    var keys = Object.keys(rows[0]);
    var wrap = el("div", "scroll");
    var table = el("table");
    table.setAttribute("aria-label", q.id + " 결과 표");
    buildTable(table, keys.map(function (k) { return { label: COLUMN_LABELS[k] || k, key: k }; }),
      rows.map(function (r) { return keys.map(function (k) { return formatValue(r[k]); }); }));
    wrap.appendChild(table);
    box.appendChild(wrap);
  }

  function renderQuestions(data) {
    var list = document.getElementById("question-list");
    var initial = (location.hash || "").replace("#", "");
    if (!data.questions.some(function (q) { return q.id === initial; })) initial = data.questions[0].id;
    data.questions.forEach(function (q) {
      var label = el("label", "choice");
      var input = el("input");
      input.type = "radio";
      input.name = "question";
      input.value = q.id;
      input.checked = q.id === initial;
      input.addEventListener("change", function () { renderAnswer(q); });
      label.appendChild(input);
      label.appendChild(el("span", "qid", q.id));
      label.appendChild(el("span", "qtext", q.question));
      list.appendChild(label);
      if (input.checked) renderAnswer(q);
    });
  }

  function flowItem(step, text) {
    var li = el("li");
    li.appendChild(el("span", "step", step));
    li.appendChild(document.createTextNode(" — " + text));
    return li;
  }

  function stateCell(n) {
    return { text: String(n), cls: "num dot " + (n === 0 ? "ok" : "bad") };
  }

  function renderPipeline(p) {
    var flow = document.getElementById("pipeline-flow");
    flow.appendChild(flowItem("초안", "닫는 문구 초안 " + p.drafts + "건"));
    flow.appendChild(flowItem("판정", "닫음 " + p.judge.close + "건, 보류 " + p.judge.hold + "건(보류는 실행 대상에서 빠짐)"));
    flow.appendChild(flowItem("독립 검사", "닫음 판정 " + (p.check.passed + p.check.failed) + "건 중 통과 " + p.check.passed + "건, 걸림 " + p.check.failed + "건"));
    flow.appendChild(flowItem("실행", "통과한 " + p.executed + "건만 복사본 데이터베이스에서 닫음"));
    flow.appendChild(flowItem("사후 검사", "실행 뒤 저장된 값을 다시 읽어 틀린 실행 " + p.post_check.wrong_executions + "건"));

    buildTable(document.getElementById("pipeline-compare"),
      [{ label: "방식" }, { label: "실행 건수" }, { label: "틀린 실행 건수" }],
      [[{ text: "검사 없이 실행" }, { text: String(p.without_check.executed), cls: "num" }, stateCell(p.without_check.wrong_executions)],
       [{ text: "독립 검사 뒤 실행" }, { text: String(p.executed), cls: "num" }, stateCell(p.post_check.wrong_executions)]]);

    var kinds = Object.keys(p.check.failures_by_kind);
    buildTable(document.getElementById("pipeline-failures"),
      [{ label: "틀린 칸" }, { label: "종류 코드" }, { label: "걸린 건수" }],
      kinds.map(function (k) {
        return [{ text: FAILURE_LABELS[k] || k }, { text: k }, { text: String(p.check.failures_by_kind[k]), cls: "num" }];
      }));
  }

  function renderTransfer() {
    buildTable(document.getElementById("transfer-table"),
      [{ label: "정비 기록 감사 저장소" }, { label: "상품 정보 검수(추정)" }],
      TRANSFER_ROWS.map(function (r) { return [{ text: r[0], cls: "wrap" }, { text: r[1], cls: "wrap" }]; }));
  }

  try {
    var data = JSON.parse(document.getElementById("demo-data").textContent);
    bindNumbers(data);
    renderQuestions(data);
    renderPipeline(data.pipeline);
    renderTransfer();
    document.documentElement.setAttribute("data-ready", "yes");
  } catch (err) {
    var main = document.querySelector("main");
    main.insertBefore(el("p", "bad", "데모 자료를 읽지 못했다: " + err.message), main.firstChild);
    throw err;
  }
})();
