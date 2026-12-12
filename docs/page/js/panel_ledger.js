// '장부 값 바꾸기': 시트 행 한 칸을 브라우저 안 사본에서 고친 뒤 어긋남 찾기 도구를 다시 돌린다.
// 방금 고친 행이 도구 결과에 잡히는지 본다. 원본 불변 표를 고치려 하면 트리거 오류가 그대로 보인다.
(function (D) {
  "use strict";

  var rows = [];
  var editable = [];
  var edited = null; // 방금 고친 행 번호

  function box() { return D.byId("ledger-result"); }
  function rowNo() { return Number(D.byId("ledger-row").value); }

  function isEdited(r) { return edited !== null && r.row_no === edited; }

  // 표 첫 칸 표시: 고치기 전과 견줘 새로 생기거나 바뀐 행(Python compare가 정함), 그다음 방금 고친 행 번호
  function markOf(r, i, changes) {
    if (changes && changes.new_rows.indexOf(i) >= 0) return { text: "방금 고친 결과로 생긴 어긋남", cls: "dot bad mark" };
    if (isEdited(r)) return { text: "방금 고친 행", cls: "dot bad mark" };
    return { text: "" };
  }

  function mismatchTable(result, changes) {
    var keys = result.rows.length ? Object.keys(result.rows[0]) : [];
    var wrap = D.el("div", "scroll");
    var table = D.el("table");
    table.setAttribute("aria-label", "어긋남 찾기 결과 표");
    var marks = result.rows.map(function (r, i) { return markOf(r, i, changes); });
    D.buildTable(table, [{ label: "" }].concat(keys.map(function (k) { return { label: D.label(k), key: k }; })),
      result.rows.map(function (r, i) {
        return [marks[i]].concat(keys.map(function (k) { return D.formatValue(r[k]); }));
      }));
    marks.forEach(function (m, i) { if (m.text) table.tBodies[0].rows[i].className = "picked"; });
    wrap.appendChild(table);
    return wrap;
  }

  function summary(reply) {
    var count = "어긋남 " + reply.result.count + "건";
    var changes = reply.changes;
    if (edited === null || !changes) return count + ".";
    var made = changes.new_rows.length;
    var gone = changes.gone.length;
    var hit = reply.result.rows.some(isEdited);
    var parts = [count + "(고치기 전 " + changes.before_count + "건)."];
    if (made) parts.push("방금 고친 결과로 생긴 어긋남 " + made + "건.");
    if (gone) parts.push("고쳐서 사라진 어긋남 " + gone + "건.");
    if (!made && !gone) parts.push("고치기 전과 어긋남이 같다.");
    if (!hit && !made) parts.push("방금 고친 " + edited + "행은 어긋남이 아니다.");
    return parts.join(" ");
  }

  function renderFind(reply) {
    return function (target) {
      target.appendChild(D.el("p", "call-label", "부른 도구 함수: " + reply.call + (reply.saved ? " (사본)" : "")));
      if (reply.raised) {
        target.appendChild(D.errorBlock(reply.raised));
      } else {
        target.appendChild(D.el("p", "count", summary(reply)));
        target.appendChild(mismatchTable(reply.result, reply.changes));
      }
      target.appendChild(D.rawBlock(reply));
    };
  }

  // 고치지 않는 칸은 글로, 도구가 견주는 칸만 입력 칸으로 보인다.
  function renderFields() {
    var holder = D.byId("ledger-fields");
    holder.textContent = "";
    var row = rows.filter(function (r) { return r.row_no === rowNo(); })[0];
    var facts = D.el("dl", "facts");
    var inputs = D.el("div", "fields-row");
    Object.keys(row).forEach(function (key) {
      if (editable.indexOf(key) < 0) {
        facts.appendChild(D.el("dt", "", D.label(key)));
        facts.appendChild(D.el("dd", "", row[key] === null ? "—" : row[key]));
        return;
      }
      var input = D.textInput("ledger-field-" + key, row[key]);
      input.setAttribute("data-edit", key);
      input.addEventListener("keydown", function (e) { if (e.key === "Enter") save(); });
      inputs.appendChild(D.field(D.label(key) + " (" + key + ")", input));
    });
    holder.appendChild(facts);
    holder.appendChild(D.el("p", "pane-label", "고칠 수 있는 칸(도구가 견주는 칸)"));
    holder.appendChild(inputs);
  }

  function values() {
    var out = {};
    D.byId("ledger-fields").querySelectorAll("[data-edit]").forEach(function (input) {
      out[input.getAttribute("data-edit")] = input.value;
    });
    return out;
  }

  function refreshRows(domain) {
    return D.callPython("demo_ledger", "rows", domain).then(function (reply) {
      rows = reply.rows;
      renderFields();
    });
  }

  function save() {
    var domain = D.domainId;
    var number = rowNo();
    var given = JSON.stringify(values());
    D.runInto(box(), async function () {
      var reply = await D.callPython("demo_ledger", "save", domain, number, given);
      edited = number;
      await refreshRows(domain);
      return renderFind(reply);
    });
  }

  function reset() {
    var domain = D.domainId;
    D.runInto(box(), async function () {
      await D.callPython("demo_ledger", "reset", domain);
      edited = null;
      await refreshRows(domain);
      var reply = await D.callPython("demo_ledger", "find", domain);
      return function (target) {
        target.appendChild(D.el("p", "aside", "사본을 지우고 원본에서 다시 복사했다. 원본 데이터베이스는 처음부터 그대로다."));
        renderFind(reply)(target);
      };
    });
  }

  function tryImmutable() {
    var domain = D.domainId;
    D.runInto(box(), async function () {
      var reply = await D.callPython("demo_ledger", "try_immutable", domain);
      return function (target) {
        target.appendChild(D.el("p", "call-label", "사본에서 돌린 SQL"));
        target.appendChild(D.codeBlock(reply.sql));
        if (reply.raised) {
          target.appendChild(D.el("p", "verdict dot ok", "막힘: 원본 기록은 고칠 수 없다(정정 행을 더하는 길만 있다)"));
          target.appendChild(D.errorBlock(reply.raised));
        } else {
          target.appendChild(D.el("p", "verdict dot bad", "막히지 않았다"));
        }
        target.appendChild(D.rawBlock(reply));
      };
    });
  }

  function renderDomain(domain) {
    var stored = D.examples().ledger;
    rows = stored.rows;
    editable = stored.editable;
    edited = null;
    D.byId("ledger-lead").textContent = domain.ledger.lead;
    D.byId("ledger-row-label").textContent = domain.ledger.rowLabel;
    D.byId("ledger-immutable").textContent = domain.ledger.immutableLabel;
    var select = D.byId("ledger-row");
    select.textContent = "";
    rows.forEach(function (r) {
      var option = D.el("option", "", r.row_no + "행 · " + r.sheet_date + " · " + (r.request_id || "번호 없음"));
      option.value = String(r.row_no);
      select.appendChild(option);
    });
    renderFields();
    var q = D.domainData().questions.filter(function (x) { return /mismatch$/.test(x.tool); })[0];
    D.showStored(box(), renderFind({ call: D.callText(q.tool, q.params), result: q.result }));
    // 분야를 바꾸면 그 분야의 사본을 처음으로 돌린다(보이는 행과 사본이 늘 같게)
    if (D.isReady()) D.callPython("demo_ledger", "reset", domain.id);
    liveIfStored();
  }

  // 실행 환경이 준비된 뒤 이 탭을 보면, 저장된 첫 결과를 실제 실행 결과로 바꾼다.
  function liveIfStored() {
    if (!D.isReady() || D.currentTab() !== "ledger" || box().getAttribute("data-source") !== "stored") return;
    var domain = D.domainId;
    D.runInto(box(), async function () { return renderFind(await D.callPython("demo_ledger", "find", domain)); });
  }

  D.initLedgerTab = function () {
    D.byId("ledger-row").addEventListener("change", renderFields);
    D.byId("ledger-save").addEventListener("click", save);
    D.byId("ledger-reset").addEventListener("click", reset);
    D.byId("ledger-immutable").addEventListener("click", tryImmutable);
    D.onDomain(renderDomain);
    D.onReady(liveIfStored);
    D.onTab(liveIfStored);
  };
})(Demo);
