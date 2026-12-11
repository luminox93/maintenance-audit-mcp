// 닫는 문구 검사기: 초안 12건 중 하나를 골라 다섯 칸을 고치고, 독립 검사와 같은 함수로 본다.
(function (D) {
  "use strict";

  var FIELD_LABELS = ["장비 번호", "증상", "조치", "부품 번호", "정비 날짜"];
  var current = null; // Python이 돌려준 초안 정보(나눈 칸, 맞는 값, 칸별 틀림 코드)

  function inputs() {
    return FIELD_LABELS.map(function (_, i) { return D.byId("close-field-" + i); });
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

  function load(requestId) {
    current = null;
    setButtons(false);
    setFields(null);
    D.runInto(D.byId("close-result"), async function () {
      var info = await D.callPython("demo_close", "draft", requestId);
      return function (box) {
        current = info;
        setFields(info.fields || [info.draft_text, "", "", "", ""]);
        setButtons(true);
        box.appendChild(D.el("p", "aside", "초안 " + info.request_id + "을 불러왔다. 칸을 고친 뒤 검사한다."));
        box.appendChild(D.codeBlock(info.draft_text));
      };
    });
  }

  function show(reply) {
    return function (box) {
      var codes = current.field_codes;
      inputs().forEach(function (input, i) {
        if (reply.failures.indexOf(codes[i]) >= 0) input.setAttribute("aria-invalid", "true");
        else input.removeAttribute("aria-invalid");
      });
      box.appendChild(D.el("p", reply.passed ? "verdict ok dot" : "verdict bad dot",
        reply.passed ? "통과: 다섯 칸이 원자료와 모두 같다" : "걸림: " + reply.failures.join(", ")));
      box.appendChild(D.el("p", "call-label", "검사한 문구(다섯 칸을 구분자로 이음)"));
      box.appendChild(D.codeBlock(reply.text));
      var table = D.el("table");
      table.setAttribute("aria-label", "칸별 검사 결과");
      var given = inputs().map(function (input) { return input.value; });
      D.buildTable(table,
        [{ label: "칸" }, { label: "틀림 코드" }, { label: "넣은 값" }, { label: "원자료 값" }, { label: "결과" }],
        FIELD_LABELS.map(function (label, i) {
          var bad = reply.failures.indexOf(codes[i]) >= 0;
          return [{ text: label }, { text: codes[i] }, { text: given[i] },
            { text: current.expected ? current.expected[i] : "—" },
            { text: bad ? "다름" : "같음", cls: "dot " + (bad ? "bad" : "ok") }];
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
    var fields = JSON.stringify(inputs().map(function (input) { return input.value; }));
    D.runInto(D.byId("close-result"), async function () {
      return show(await D.callPython("demo_close", "check_text", requestId, fields));
    });
  }

  D.initCloseLab = function () {
    var files = JSON.parse(D.byId("repo-files").textContent);
    var drafts = JSON.parse(files["data/fixtures/source.json"]).close_draft;
    var select = D.byId("close-draft");
    drafts.forEach(function (d) {
      var option = D.el("option", "", d.request_id + " · " + d.draft_text);
      option.value = d.request_id;
      select.appendChild(option);
    });
    var fieldBox = D.byId("close-fields");
    FIELD_LABELS.forEach(function (label, i) {
      fieldBox.appendChild(D.field((i + 1) + ". " + label, D.textInput("close-field-" + i, "")));
    });
    setButtons(false);
    select.addEventListener("change", function () { if (select.value) load(select.value); });
    D.byId("close-run").addEventListener("click", check);
    D.byId("close-fill-expected").addEventListener("click", function () {
      if (current && current.expected) setFields(current.expected);
    });
    D.byId("close-restore").addEventListener("click", function () {
      if (current) setFields(current.fields || [current.draft_text, "", "", "", ""]);
    });
  };
})(Demo);
