// 화면 공통 도구: 요소 만들기, 표 그리기, 값 표시. 사용자 입력과 결과는 textContent로만 넣는다.
var Demo = window.Demo = window.Demo || {};
(function (D) {
  "use strict";

  D.COLUMN_LABELS = {
    request_id: "정비 요청 번호", opened_at: "요청 일시", symptom: "증상", status: "상태",
    performed_at: "정비 일시", action: "조치", part_id: "부품 번호", closed_at: "닫은 일시",
    part_name: "부품 이름", location: "위치", equipment_id: "장비 번호", moved_at: "이동 일시",
    has_draft: "닫는 문구 초안", first_request_id: "앞 정비 요청 번호",
    next_request_id: "다음 정비 요청 번호", first_performed_at: "앞 정비 일시",
    next_opened_at: "다음 요청 일시", gap_days: "간격(일)", kind: "어긋남 종류",
    row_no: "정비 시트 행 번호", sheet_value: "정비 시트 값", request_value: "정비 요청 값",
    request_no: "부품 신청 번호", requested_at: "신청 일시", waiting_days: "기다린 날 수",
    window_days: "재발 기준 일수", as_of: "기준일", performed_date: "정비 날짜",
    draft_text: "닫는 문구 초안", sheet_date: "정비 시트 날짜", in_service_date: "투입 날짜"
  };
  D.VALUE_LABELS = {
    closed: "닫힘", open: "열림", shipped: "보냄", requested: "신청함", received: "받음",
    equipment_mismatch: "장비 번호 다름", missing_in_sheet: "정비 시트에 없음",
    status_mismatch: "상태 다름", unknown_request: "없는 정비 요청 번호"
  };
  D.FAILURE_LABELS = {
    wrong_date: "날짜", wrong_action: "조치", wrong_equipment: "장비 번호",
    wrong_part: "부품 번호", wrong_symptom: "증상", malformed_text: "칸 수"
  };

  D.el = function (tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = String(text);
    return node;
  };

  // 글을 node 뒤에 붙이되, R-003·S-0032 같은 번호와 2025-03-31 같은 날짜는 줄 끝에서 갈리지 않게 묶는다(글자는 그대로).
  var ID_TOKEN = /([A-Z]{1,3}-\d+|\d{4}-\d{2}-\d{2})/;
  D.textWithIds = function (node, text) {
    String(text).split(ID_TOKEN).forEach(function (part, i) {
      if (!part) return;
      node.appendChild(i % 2 ? D.el("span", "nowrap", part) : document.createTextNode(part));
    });
    return node;
  };

  D.byId = function (id) { return document.getElementById(id); };

  D.pick = function (data, path) {
    return path.split(".").reduce(function (obj, key) { return obj == null ? obj : obj[key]; }, data);
  };

  D.formatValue = function (value) {
    if (value === null || value === undefined) return { text: "—", cls: "empty" };
    if (typeof value === "boolean") return { text: value ? "있음" : "없음", cls: value ? "" : "empty" };
    if (typeof value === "number") return { text: String(value), cls: "num" };
    var text = String(value);
    if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$/.test(text)) return { text: text.replace("T", " "), cls: "" };
    var named = D.valueLabel(text);
    if (named) return { text: named + " (" + text + ")", cls: "" };
    return { text: text, cls: "" };
  };

  function headerCell(label, key) {
    var th = D.el("th", "", label);
    if (key) th.appendChild(D.el("span", "key", key));
    th.scope = "col";
    return th;
  }

  // columns: [{label, key}], rows: [[{text, cls}]]
  D.buildTable = function (table, columns, rows) {
    table.textContent = "";
    var head = table.createTHead().insertRow();
    columns.forEach(function (c) { head.appendChild(headerCell(c.label, c.key)); });
    var body = table.createTBody();
    rows.forEach(function (row) {
      var tr = body.insertRow();
      row.forEach(function (cell) { tr.appendChild(D.el("td", cell.cls || "", cell.text)); });
    });
  };

  // 칸 이름 목록과 값 목록(목록의 목록)으로 가로 스크롤 표를 만든다.
  D.valueTable = function (label, keys, valueRows) {
    var wrap = D.el("div", "scroll");
    var table = D.el("table");
    table.setAttribute("aria-label", label);
    D.buildTable(table, keys.map(function (k) { return { label: D.label(k), key: k }; }),
      valueRows.map(function (r) { return r.map(D.formatValue); }));
    wrap.appendChild(table);
    return wrap;
  };

  D.objectTable = function (label, rows) {
    if (!rows.length) return D.el("p", "aside", "행 없음");
    var keys = Object.keys(rows[0]);
    return D.valueTable(label, keys, rows.map(function (r) { return keys.map(function (k) { return r[k]; }); }));
  };

  D.codeBlock = function (text) {
    var pre = D.el("pre");
    pre.appendChild(D.el("code", "", text));
    return pre;
  };

  // 원본 JSON 보기: 저장소 함수가 돌려준 값을 그대로 보인다(끝에서 끝 확인도 이 값을 읽는다).
  D.rawBlock = function (value) {
    var details = D.el("details", "raw");
    details.appendChild(D.el("summary", "", "원본 JSON 보기"));
    var pre = D.el("pre");
    var code = D.el("code", "", JSON.stringify(value, null, 1));
    code.setAttribute("data-raw", "");
    pre.appendChild(code);
    details.appendChild(pre);
    return details;
  };

  D.errorBlock = function (raised) {
    var box = D.el("div", "error-box");
    box.appendChild(D.el("p", "bad", "예외: " + raised.type));
    box.appendChild(D.codeBlock(raised.message));
    return box;
  };

  D.button = function (text, onClick, cls) {
    var b = D.el("button", cls || "", text);
    b.type = "button";
    b.addEventListener("click", onClick);
    return b;
  };

  D.field = function (labelText, input, hint) {
    var wrap = D.el("div", "field");
    var label = D.el("label", "", labelText);
    label.htmlFor = input.id;
    wrap.appendChild(label);
    wrap.appendChild(input);
    if (hint) {
      var note = D.el("span", "hint", hint);
      note.id = input.id + "-hint";
      input.setAttribute("aria-describedby", note.id);
      wrap.appendChild(note);
    }
    return wrap;
  };

  D.textInput = function (id, value) {
    var input = D.el("input");
    input.type = "text";
    input.id = id;
    input.value = value == null ? "" : String(value);
    input.autocomplete = "off";
    input.spellcheck = false;
    return input;
  };

  // 결과 칸에 상태를 남긴다: busy → done(성공·오류 모두). 끝에서 끝 확인이 이 값을 기다린다.
  D.setState = function (box, state) { box.setAttribute("data-state", state); };
})(Demo);
