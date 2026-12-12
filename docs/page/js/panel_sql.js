// 'SQL': 예시 질의 알약(저장소 질의 5개와 예시 둘) 또는 자유 입력을 읽기 전용 연결에서 돌린다.
// SQL은 이 브라우저 메모리 안 데이터베이스에만 닿는다. 쓰기는 연결이 막는다.
(function (D) {
  "use strict";

  var defaults = {};

  function area() { return D.byId("sql-text"); }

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
    paramNames(area().value).forEach(function (name) {
      var input = D.textInput("sql-param-" + name, name in before ? before[name] : defaults[name]);
      input.setAttribute("data-param", name);
      box.appendChild(D.field(":" + name, input, "빈 칸은 NULL, 숫자 글은 정수"));
    });
  }

  function show(reply) {
    return function (box) {
      if (reply.time_limited) {
        box.appendChild(D.el("p", "verdict dot bad", "시간 한도 " + reply.time_limit_s + "초로 멈춤"));
        box.appendChild(D.el("p", "aside", "브라우저 탭이 얼지 않게 한 문장을 " + reply.time_limit_s +
          "초까지만 돌린다. 끝없는 재귀 질의라면 끝나는 조건(WHERE x < 1000 같은)을 넣는다."));
        box.appendChild(D.errorBlock(reply.raised));
      } else if (reply.raised) {
        box.appendChild(D.el("p", "verdict dot bad", "막힘·오류: " + reply.raised.type));
        box.appendChild(D.errorBlock(reply.raised));
      } else if (!reply.columns.length) {
        box.appendChild(D.el("p", "count", "행을 돌려주지 않는 문장이다."));
      } else {
        box.appendChild(D.el("p", "count", "결과 " + reply.count + "행" +
          (reply.truncated ? " (상한 " + reply.row_limit + "행에서 자름)" : "")));
        if (reply.rows.length) box.appendChild(D.valueTable("SQL 결과 표", reply.columns, reply.rows));
      }
      box.appendChild(D.rawBlock(reply));
    };
  }

  function run() {
    var sql = area().value;
    var params = JSON.stringify(currentValues());
    var domain = D.domainId;
    D.runInto(D.byId("sql-result"), async function () {
      return show(await D.callPython("demo_sql", "run_sql", sql, params, "readonly", domain));
    });
  }

  function press(id) {
    D.byId("sql-pills").querySelectorAll("button").forEach(function (b) {
      b.setAttribute("aria-pressed", b.getAttribute("data-example") === id ? "true" : "false");
    });
  }

  function load(id, sql, andRun) {
    area().value = sql;
    press(id);
    renderParams();
    if (andRun) run();
  }

  function renderDomain(cfg) {
    defaults = {};
    D.domainData().questions.forEach(function (q) {
      Object.keys(q.params).forEach(function (k) { defaults[k] = String(q.params[k]); });
    });
    var pills = D.byId("sql-pills");
    pills.textContent = "";
    var files = D.block("repo-files");
    var examples = Object.keys(files).sort().filter(function (path) { return path.indexOf(cfg.queryPrefix) === 0; })
      .map(function (path) {
        var name = path.slice(cfg.queryPrefix.length);
        return { id: name, label: name, sql: files[path] };
      }).concat(cfg.sqlExamples);
    examples.forEach(function (ex) {
      var b = D.button(ex.label, function () { load(ex.id, ex.sql, true); });
      b.setAttribute("data-example", ex.id);
      pills.appendChild(b);
    });
    load(examples[0].id, examples[0].sql, false);
    var result = D.byId("sql-result");
    result.textContent = "";
    D.setState(result, "idle");
  }

  D.initSqlTab = function () {
    area().addEventListener("input", function () { press(null); renderParams(); });
    area().addEventListener("keydown", function (e) {
      if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); run(); }
    });
    D.byId("sql-run").addEventListener("click", run);
    D.onDomain(renderDomain);
  };
})(Demo);
