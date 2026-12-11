// SQL 실험대: 고른 분야의 저장소 질의 5개 원문을 고쳐 돌리거나 자유 SQL 한 문장을 돌린다.
// 모든 SQL은 사용자 브라우저 메모리 안 데이터베이스(분야마다 하나)에만 닿는다.
(function (D) {
  "use strict";

  var all = null; // 페이지에 넣은 저장소 파일
  var files = {};
  var defaults = {};

  function textArea() { return D.byId("sql-text"); }

  function paramNames(sql) {
    var names = [];
    var re = /:([A-Za-z_][A-Za-z0-9_]*)/g;
    var m;
    while ((m = re.exec(sql))) if (names.indexOf(m[1]) < 0) names.push(m[1]);
    return names;
  }

  function currentValues() {
    var values = {};
    D.byId("sql-params").querySelectorAll("[data-param]").forEach(function (input) {
      values[input.getAttribute("data-param")] = input.value;
    });
    return values;
  }

  function renderParams() {
    var before = currentValues();
    var box = D.byId("sql-params");
    box.textContent = "";
    paramNames(textArea().value).forEach(function (name) {
      var value = name in before ? before[name] : defaults[name];
      var input = D.textInput("sql-param-" + name, value);
      input.setAttribute("data-param", name);
      box.appendChild(D.field(":" + name, input, "빈 칸은 NULL, 숫자 글은 정수로 넘긴다"));
    });
    if (!box.childNodes.length) box.appendChild(D.el("p", "aside", "이 SQL에는 매개변수가 없다."));
  }

  function setTarget(target) {
    D.byId("sql-target-" + target).checked = true;
  }

  function target() {
    return D.byId("sql-target-practice").checked ? "practice" : "readonly";
  }

  function load(sql) {
    textArea().value = sql;
    renderParams();
  }

  function show(reply) {
    return function (box) {
      var where = reply.target === "practice" ? "쓰기 가능한 연습 복사본" : "읽기 전용 연결";
      box.appendChild(D.el("p", "call-label", where + " · 실행 시간 " + reply.elapsed_ms + " ms"));
      if (reply.raised) {
        box.appendChild(D.errorBlock(reply.raised));
      } else {
        var note = "결과 " + reply.count + "행";
        if (reply.truncated) note += " (상한 " + reply.row_limit + "행에서 자름)";
        if (!reply.columns.length) note = "행을 돌려주지 않는 문장이다. 바뀐 행 수 누계 " + reply.changes;
        box.appendChild(D.el("p", "count", note));
        if (reply.columns.length && reply.rows.length) {
          box.appendChild(D.valueTable("SQL 결과 표", reply.columns, reply.rows));
        }
      }
      box.appendChild(D.rawBlock(reply));
    };
  }

  function run() {
    var sql = textArea().value;
    var params = JSON.stringify(currentValues());
    var where = target();
    var domain = D.domainId;
    D.runInto(D.byId("sql-result"), async function () {
      return show(await D.callPython("demo_sql", "run_sql", sql, params, where, domain));
    });
  }

  function resetPractice() {
    var domain = D.domainId;
    D.runInto(D.byId("sql-result"), async function () {
      var reply = await D.callPython("demo_sql", "reset_practice", domain);
      return function (box) {
        box.appendChild(D.el("p", "count", reply.removed ? "연습 복사본을 지웠다. 다음 실행 때 원본에서 다시 복사한다."
          : "연습 복사본이 아직 없다. 다음 실행 때 원본에서 복사한다."));
        box.appendChild(D.rawBlock(reply));
      };
    });
  }

  function renderDomain(cfg) {
    files = {};
    defaults = {};
    Object.keys(all).sort().forEach(function (path) {
      if (path.indexOf(cfg.queryPrefix) === 0) files[path.slice(cfg.queryPrefix.length)] = all[path];
    });
    D.domainData().questions.forEach(function (q) {
      Object.keys(q.params).forEach(function (k) { defaults[k] = String(q.params[k]); });
    });
    var preset = D.byId("sql-preset");
    preset.textContent = "";
    Object.keys(files).forEach(function (name) {
      var option = D.el("option", "", cfg.queryPrefix + name);
      option.value = name;
      preset.appendChild(option);
    });
    D.byId("sql-params").textContent = "";
    load(files[preset.value]);
    setTarget("readonly");
    var box = D.byId("sql-examples");
    box.textContent = "";
    cfg.sqlExamples.forEach(function (ex) {
      var b = D.button(ex.label, function () { load(ex.sql); setTarget(ex.target); run(); }, "link-button");
      b.setAttribute("data-example", ex.id);
      box.appendChild(b);
    });
    var result = D.byId("sql-result");
    result.textContent = "";
    D.setState(result, "idle");
  }

  D.initSqlLab = function () {
    all = JSON.parse(D.byId("repo-files").textContent);
    var preset = D.byId("sql-preset");
    preset.addEventListener("change", function () { load(files[preset.value]); setTarget("readonly"); });
    textArea().addEventListener("input", renderParams);
    D.byId("sql-run").addEventListener("click", run);
    D.byId("sql-reset").addEventListener("click", resetPractice);
    D.onDomain(renderDomain);
  };
})(Demo);
