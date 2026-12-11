// 도구 실험대: 고른 분야의 도구 6개 중 하나를 고르고 입력을 바꿔 저장소의 같은 도구 함수를 부른다.
(function (D) {
  "use strict";

  // 입력 칸 안내 글은 분야 설정(domains.js)에 있다. 입력 검사는 Python 도구 함수가 한다.
  function select() { return D.byId("tool-select"); }
  function params() { return D.current().toolParams; }

  function renderParams(tool, values) {
    var box = D.byId("tool-params");
    box.textContent = "";
    params()[tool].forEach(function (p) {
      var input = D.textInput("tool-param-" + p.name, values && values[p.name]);
      input.setAttribute("data-param", p.name);
      if (p.list) input.setAttribute("list", p.list);
      box.appendChild(D.field(D.label(p.name) + " (" + p.name + ")", input, p.hint));
    });
  }

  function fill(tool, given) {
    select().value = tool;
    var values = {};
    Object.keys(given).forEach(function (k) { values[k] = String(given[k]); });
    renderParams(tool, values);
  }

  function readParams() {
    var values = {};
    D.byId("tool-params").querySelectorAll("[data-param]").forEach(function (input) {
      values[input.getAttribute("data-param")] = input.value;
    });
    return values;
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
    var given = readParams();
    D.runInto(D.byId("tool-result"), async function () {
      return show(await D.callPython("demo_tools", "call_tool", tool, JSON.stringify(given)));
    });
  }

  function exampleButton(label, tool, given, key) {
    var b = D.button(label, function () { fill(tool, given); run(); }, "link-button");
    b.setAttribute("data-example", key);
    return b;
  }

  function renderDomain(cfg) {
    select().textContent = "";
    Object.keys(cfg.toolParams).forEach(function (name) {
      var option = D.el("option", "", name);
      option.value = name;
      select().appendChild(option);
    });
    renderParams(select().value);
    var examples = D.byId("tool-examples");
    examples.textContent = "";
    D.domainData().questions.forEach(function (q) {
      examples.appendChild(exampleButton(q.id + " " + q.question, q.tool, q.params, q.id));
    });
    var wrong = D.byId("tool-wrong-examples");
    wrong.textContent = "";
    cfg.wrongExamples.forEach(function (w, i) {
      wrong.appendChild(exampleButton(w.label, w.tool, w.params, "wrong-" + (i + 1)));
    });
    var box = D.byId("tool-result");
    box.textContent = "";
    D.setState(box, "idle");
  }

  D.initToolLab = function () {
    select().addEventListener("change", function () { renderParams(select().value); });
    D.byId("tool-run").addEventListener("click", run);
    D.onDomain(renderDomain);
  };
})(Demo);
