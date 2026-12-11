// 도구 실험대: 도구 6개 중 하나를 고르고 입력을 바꿔 저장소의 같은 도구 함수를 브라우저 안에서 부른다.
(function (D) {
  "use strict";

  // 입력 칸 안내 글만 둔다. 입력 검사는 Python 도구 함수가 한다.
  var TOOL_PARAMS = {
    robot_history: [{ name: "equipment_id", hint: "꼴 R-000, 반드시 넣음" }],
    part_location: [{ name: "part_id", hint: "꼴 P-000, 빈 칸이면 모든 부품" }],
    open_issues: [{ name: "equipment_id", hint: "꼴 R-000, 빈 칸이면 모든 장비" }],
    recurrence_check: [{ name: "window_days", hint: "1~60 정수, 빈 칸이면 기본값 10" }],
    find_mismatch: [{ name: "kind", hint: "4종 가운데 하나, 빈 칸이면 모두", list: "mismatch-kinds" }],
    waiting_parts: [{ name: "as_of", hint: "YYYY-MM-DD, 빈 칸이면 기본값 2025-03-31" }]
  };
  var WRONG_EXAMPLES = [
    { label: "틀린 입력: 장비 번호 R-3", tool: "robot_history", params: { equipment_id: "R-3" } },
    { label: "틀린 입력: 재발 기준 61일", tool: "recurrence_check", params: { window_days: "61" } },
    { label: "틀린 입력: 없는 날짜 2025-02-30", tool: "waiting_parts", params: { as_of: "2025-02-30" } }
  ];

  function select() { return D.byId("tool-select"); }

  function renderParams(tool, values) {
    var box = D.byId("tool-params");
    box.textContent = "";
    TOOL_PARAMS[tool].forEach(function (p) {
      var input = D.textInput("tool-param-" + p.name, values && values[p.name]);
      input.setAttribute("data-param", p.name);
      if (p.list) input.setAttribute("list", p.list);
      box.appendChild(D.field((D.COLUMN_LABELS[p.name] || p.name) + " (" + p.name + ")", input, p.hint));
    });
  }

  function fill(tool, params) {
    select().value = tool;
    var values = {};
    Object.keys(params).forEach(function (k) { values[k] = String(params[k]); });
    renderParams(tool, values);
  }

  function readParams() {
    var params = {};
    D.byId("tool-params").querySelectorAll("[data-param]").forEach(function (input) {
      params[input.getAttribute("data-param")] = input.value;
    });
    return params;
  }

  function show(reply) {
    return function (box) {
      box.appendChild(D.el("p", "call-label", "브라우저 안에서 부른 도구 함수"));
      box.appendChild(D.codeBlock(reply.call));
      var result = reply.result;
      if (reply.raised) {
        box.appendChild(D.errorBlock(reply.raised));
      } else if (result && result.error) {
        box.appendChild(D.el("p", "bad", "도구가 돌려준 오류 꼴: error = " + result.error));
        box.appendChild(D.codeBlock(result.detail));
      } else {
        box.appendChild(D.el("p", "count", "결과 " + result.count + "행"));
        box.appendChild(D.objectTable(reply.call + " 결과 표", result.rows));
      }
      box.appendChild(D.rawBlock(reply));
    };
  }

  function run() {
    var tool = select().value;
    var params = readParams();
    D.runInto(D.byId("tool-result"), async function () {
      return show(await D.callPython("demo_tools", "call_tool", tool, JSON.stringify(params)));
    });
  }

  function exampleButton(label, tool, params) {
    return D.button(label, function () { fill(tool, params); run(); }, "link-button");
  }

  D.initToolLab = function (stored) {
    Object.keys(TOOL_PARAMS).forEach(function (name) {
      var option = D.el("option", "", name);
      option.value = name;
      select().appendChild(option);
    });
    select().addEventListener("change", function () { renderParams(select().value); });
    renderParams(select().value);
    var examples = D.byId("tool-examples");
    stored.questions.forEach(function (q) {
      var b = exampleButton(q.id + " " + q.question, q.tool, q.params);
      b.setAttribute("data-example", q.id);
      examples.appendChild(b);
    });
    var wrong = D.byId("tool-wrong-examples");
    WRONG_EXAMPLES.forEach(function (w, i) {
      var b = exampleButton(w.label, w.tool, w.params);
      b.setAttribute("data-example", "wrong-" + (i + 1));
      wrong.appendChild(b);
    });
    D.byId("tool-run").addEventListener("click", run);
  };
})(Demo);
