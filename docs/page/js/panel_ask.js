// '질문하기': 질문 알약을 누르면 MCP 도구 함수를 부르고 표로 답한다. 인자를 바꿔 다시 돌린다.
// 저장된 질문 6개는 실행 환경을 받기 전에 저장된 결과(demo_results.json)를 먼저 보인다.
(function (D) {
  "use strict";

  var chosen = null; // {id, question, tool, params, result?}

  function box() { return D.byId("ask-result"); }

  D.callText = function (tool, params) {
    var args = Object.keys(params).filter(function (k) { return params[k] !== ""; })
      .map(function (k) { return k + "=" + JSON.stringify(params[k]); });
    return tool + "(" + args.join(", ") + ")";
  };

  function questions() {
    return D.domainData().questions.concat(D.current().extraQuestions);
  }

  function readParams() {
    var values = {};
    D.byId("ask-params").querySelectorAll("[data-param]").forEach(function (input) {
      values[input.getAttribute("data-param")] = input.value;
    });
    return values;
  }

  function showCall() { D.byId("ask-call").textContent = chosen.tool; }

  function render(reply) {
    return function (target) {
      target.appendChild(D.el("p", "call-label", "부른 도구 함수: " + reply.call));
      var result = reply.result;
      if (reply.raised) {
        target.appendChild(D.errorBlock(reply.raised));
      } else if (result && result.error) {
        target.appendChild(D.el("p", "bad", "도구가 돌려준 오류 꼴: error = " + result.error));
        target.appendChild(D.codeBlock(result.detail));
      } else {
        target.appendChild(D.el("p", "count", "결과 " + result.count + "행"));
        if (result.rows.length) target.appendChild(D.objectTable(reply.call + " 결과 표", result.rows));
      }
      target.appendChild(D.rawBlock(reply));
    };
  }

  function sameAsStored(params) {
    if (!chosen.result) return false;
    var keys = D.current().toolParams[chosen.tool].map(function (p) { return p.name; });
    return keys.every(function (k) {
      var stored = chosen.params[k] === undefined ? "" : String(chosen.params[k]);
      return (params[k] || "") === stored;
    });
  }

  function run() {
    var tool = chosen.tool;
    var params = readParams();
    if (!D.isReady() && sameAsStored(params)) {
      D.showStored(box(), render({ call: D.callText(tool, chosen.params), result: chosen.result }));
      return;
    }
    D.runInto(box(), async function () {
      return render(await D.callPython("demo_tools", "call_tool", tool, JSON.stringify(params)));
    });
  }

  function renderParams() {
    var holder = D.byId("ask-params");
    holder.textContent = "";
    D.current().toolParams[chosen.tool].forEach(function (p) {
      var value = chosen.params[p.name] === undefined ? "" : chosen.params[p.name];
      var input = D.textInput("ask-param-" + p.name, value);
      input.setAttribute("data-param", p.name);
      input.addEventListener("input", showCall);
      input.addEventListener("keydown", function (e) { if (e.key === "Enter") run(); });
      holder.appendChild(D.field(D.label(p.name) + " (" + p.name + ")", input, p.hint));
    });
    showCall();
  }

  function choose(q) {
    chosen = q;
    D.byId("ask-pills").querySelectorAll("button").forEach(function (b) {
      b.setAttribute("aria-pressed", b.getAttribute("data-question") === q.id ? "true" : "false");
    });
    renderParams();
    run();
  }

  function renderDomain() {
    var pills = D.byId("ask-pills");
    pills.textContent = "";
    questions().forEach(function (q) {
      var b = D.button(q.question, function () { choose(q); });
      b.setAttribute("data-question", q.id);
      b.setAttribute("aria-pressed", "false");
      pills.appendChild(b);
    });
    choose(questions()[0]);
  }

  D.initAskTab = function () {
    D.byId("ask-run").addEventListener("click", run);
    D.onDomain(renderDomain);
    D.onReady(function () { if (box().getAttribute("data-source") === "stored") run(); });
  };
})(Demo);
