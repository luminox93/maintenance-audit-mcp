// 문구 검사기: 고른 분야의 초안 하나를 골라 다섯 칸을 고치고, 독립 검사와 같은 함수로 본다.
(function (D) {
  "use strict";

  var FIELD_COUNT = 5;
  var current = null; // Python이 돌려준 초안 정보(나눈 칸, 맞는 값, 칸별 틀림 코드)

  function labels() { return D.current().close.fieldLabels; }

  function inputs() {
    var list = [];
    for (var i = 0; i < FIELD_COUNT; i++) list.push(D.byId("close-field-" + i));
    return list;
  }

  // 칸별 틀림 코드: 정비 쪽은 칸마다 코드 하나, 상품 정보 검수 쪽은 칸마다 코드 목록이다.
  function codesOf(i) {
    var codes = current.field_codes[i];
    return Array.isArray(codes) ? codes : [codes];
  }

  function isBad(i, failures) {
    return codesOf(i).some(function (code) { return failures.indexOf(code) >= 0; });
  }

  function setFields(values) {
    inputs().forEach(function (input, i) {
      input.value = values ? values[i] : "";
      input.removeAttribute("aria-invalid");
    });
  }

  function setButtons(enabled) {
    ["close-run", "close-fill-expected", "close-restore"].forEach(function (id) {
      D.byId(id).disabled = !enabled;
    });
  }

  function original() {
    return current.fields || [current.draft_text, "", "", "", ""];
  }

  function load(requestId) {
    current = null;
    setButtons(false);
    setFields(null);
    var module = D.current().close.module;
    D.runInto(D.byId("close-result"), async function () {
      var info = await D.callPython(module, "draft", requestId);
      return function (box) {
        current = info;
        setFields(original());
        setButtons(true);
        box.appendChild(D.el("p", "aside", "초안 " + info.request_id + "을 불러왔다. 칸을 고친 뒤 검사한다."));
        box.appendChild(D.codeBlock(info.draft_text));
      };
    });
  }

  function show(reply) {
    return function (box) {
      inputs().forEach(function (input, i) {
        if (isBad(i, reply.failures)) input.setAttribute("aria-invalid", "true");
        else input.removeAttribute("aria-invalid");
      });
      box.appendChild(D.el("p", reply.passed ? "verdict ok dot" : "verdict bad dot",
        reply.passed ? "통과: 다섯 칸이 원자료와 모두 맞다" : "걸림: " + reply.failures.join(", ")));
      box.appendChild(D.el("p", "call-label", "검사한 문구(다섯 칸을 구분자로 이음)"));
      box.appendChild(D.codeBlock(reply.text));
      var table = D.el("table");
      table.setAttribute("aria-label", "칸별 검사 결과");
      var given = inputs().map(function (input) { return input.value; });
      D.buildTable(table,
        [{ label: "칸" }, { label: "틀림 코드" }, { label: "넣은 값" }, { label: "원자료로 만든 값" }, { label: "결과" }],
        labels().map(function (label, i) {
          var bad = isBad(i, reply.failures);
          return [{ text: label }, { text: codesOf(i).join(", ") }, { text: given[i] },
            { text: current.expected ? current.expected[i] : "—" },
            { text: bad ? "다름" : "맞음", cls: "dot " + (bad ? "bad" : "ok") }];
        }));
      var wrap = D.el("div", "scroll");
      wrap.appendChild(table);
      box.appendChild(wrap);
      box.appendChild(D.rawBlock(reply));
    };
  }

  function check() {
    if (!current) return;
    var requestId = current.request_id;
    var module = D.current().close.module;
    var fields = JSON.stringify(inputs().map(function (input) { return input.value; }));
    D.runInto(D.byId("close-result"), async function () {
      return show(await D.callPython(module, "check_text", requestId, fields));
    });
  }

  function renderDomain(cfg) {
    current = null;
    var files = JSON.parse(D.byId("repo-files").textContent);
    var drafts = JSON.parse(files[cfg.close.source])[cfg.close.draftTable];
    var select = D.byId("close-draft");
    select.textContent = "";
    select.appendChild(D.el("option", "", "초안 고르기 (고르면 실행 환경을 켠다)"));
    select.firstChild.value = "";
    drafts.forEach(function (d) {
      var option = D.el("option", "", d.request_id + " · " + d.draft_text);
      option.value = d.request_id;
      select.appendChild(option);
    });
    D.byId("close-draft-label").textContent = cfg.close.draftLabel;
    var fieldBox = D.byId("close-fields");
    fieldBox.textContent = "";
    cfg.close.fieldLabels.forEach(function (label, i) {
      fieldBox.appendChild(D.field((i + 1) + ". " + label, D.textInput("close-field-" + i, "")));
    });
    setButtons(false);
    var box = D.byId("close-result");
    box.textContent = "";
    D.setState(box, "idle");
  }

  D.initCloseLab = function () {
    var select = D.byId("close-draft");
    select.addEventListener("change", function () { if (select.value) load(select.value); });
    D.byId("close-run").addEventListener("click", check);
    D.byId("close-fill-expected").addEventListener("click", function () {
      if (current && current.expected) setFields(current.expected);
    });
    D.byId("close-restore").addEventListener("click", function () {
      if (current) setFields(original());
    });
    D.onDomain(renderDomain);
  };
})(Demo);
