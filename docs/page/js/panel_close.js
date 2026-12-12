// 첫 탭 '문구 검사': 왼쪽 티켓 원자료, 오른쪽 고칠 수 있는 문구. 글자를 고치면 곧 Python 검사 함수가 다시 본다.
// 실행 환경을 받기 전에는 초안 그대로의 저장된 검사 결과를 보인다.
(function (D) {
  "use strict";

  var DEBOUNCE_MS = 350;
  var SEPARATOR = " | ";
  var timer = null;
  var current = null; // 저장된 검사 결과 하나(초안 그대로)

  function box() { return D.byId("close-result"); }
  function area() { return D.byId("close-text"); }
  function cfg() { return D.current().close; }
  function checks() { return D.examples().close.checks; }

  function badFields(reply) {
    return reply.field_codes.map(function (codes) {
      return codes.filter(function (code) { return reply.failures.indexOf(code) >= 0; });
    });
  }

  function failureNames(codes) {
    var names = D.current().failureLabels;
    return codes.map(function (code) { return names[code] || code; });
  }

  function render(reply) {
    return function (target) {
      var bad = badFields(reply);
      var labels = cfg().fieldLabels;
      var placed = [].concat.apply([], bad);
      var loose = reply.failures.filter(function (code) { return placed.indexOf(code) < 0; });
      target.appendChild(D.el("p", "verdict dot " + (reply.passed ? "ok" : "bad"), reply.passed
        ? "통과: 다섯 칸이 원자료와 모두 맞다" : "걸림: " + failureNames(reply.failures).join(", ")));
      var reasons = D.el("ul", "reasons");
      if (reply.fields) {
        var strip = D.el("div", "strip");
        reply.fields.forEach(function (value, i) {
          // 칸에 묶이지 않는 걸림이 있으면 다른 칸을 맞음으로 칠하지 않는다
          var cell = D.el("div", "cell" + (bad[i].length ? " bad" : loose.length ? " unsure" : ""));
          cell.setAttribute("data-field", String(i));
          cell.appendChild(D.el("span", "cell-label", labels[i] + (bad[i].length ? " · 다름" : "")));
          cell.appendChild(D.el("span", "cell-value", value === "" ? "(빈 칸)" : value));
          strip.appendChild(cell);
          if (bad[i].length) {
            reasons.appendChild(D.textWithIds(D.el("li"), labels[i] + ": 문구는 “" + value + "”, 원자료는 “" +
              (reply.expected ? reply.expected[i] : "—") + "” (" + failureNames(bad[i]).join(", ") + ")"));
          }
        });
        target.appendChild(strip);
      } else {
        reasons.appendChild(D.textWithIds(D.el("li"), "“" + SEPARATOR.trim() + "”로 나눈 칸이 " + labels.length +
          "개가 아니다. 원자료 값: " + (reply.expected || []).join(SEPARATOR)));
      }
      loose.forEach(function (code) {
        if (reply.fields) reasons.appendChild(D.textWithIds(D.el("li"), failureNames([code])[0] +
          ": 칸 하나가 아니라 문구 전체가 맞지 않는다. 원자료 값: " + (reply.expected || []).join(SEPARATOR)));
      });
      if (reasons.childNodes.length) target.appendChild(reasons);
      if (D.oddSeparator(reply.text, SEPARATOR)) {
        target.appendChild(D.el("p", "aside", "칸은 “" + SEPARATOR + "”(빈칸 하나, 세로 막대, 빈칸 하나)로 나눈다. " +
          "막대 앞뒤 빈칸이 하나보다 많거나 없으면 그 빈칸까지 칸 값으로 읽는다."));
      }
      target.appendChild(D.rawBlock(reply));
    };
  }

  function check() {
    clearTimeout(timer);
    var text = area().value;
    if (!D.isReady() && current && text === current.text) {
      D.showStored(box(), render(current));
      return;
    }
    var id = current.request_id;
    D.runInto(box(), async function () {
      return render(await D.callPython(cfg().module, "check_text", id, text));
    }, "실행 환경을 받는 중이다. 준비되면 이 문구를 바로 검사한다.");
  }

  // 바꿔 보기 단추가 바꾸지 못했을 때 까닭 한 줄(빈 글이면 지운다)
  function note(text) { D.byId("close-mutation-note").textContent = text; }

  function schedule() {
    note("");
    clearTimeout(timer);
    timer = setTimeout(check, DEBOUNCE_MS);
  }

  function renderSource() {
    var list = D.byId("close-source");
    list.textContent = "";
    cfg().fieldLabels.forEach(function (label, i) {
      list.appendChild(D.el("dt", "", label));
      list.appendChild(D.el("dd", "", current.expected ? current.expected[i] : "—"));
    });
  }

  function renderMutations() {
    var group = D.byId("close-mutations");
    group.textContent = "";
    var candidates = D.examples().close.candidates;
    cfg().mutations.forEach(function (m) {
      var b = D.button(m.label, function () {
        var changed = D.mutateText(area().value, m, candidates, SEPARATOR);
        note(changed.reason ? "바꾸지 못함: " + changed.reason : "");
        if (changed.reason) return;
        area().value = changed.text;
        check();
      });
      b.setAttribute("data-mutation", m.id);
      group.appendChild(b);
    });
    var undo = D.button("되돌리기", function () { note(""); area().value = current.text; check(); }, "reset");
    undo.setAttribute("data-mutation", "undo");
    group.appendChild(undo);
  }

  function pick(requestId) {
    current = checks().filter(function (c) { return c.request_id === requestId; })[0];
    D.byId("close-ticket").value = requestId;
    area().value = current.text;
    note("");
    renderSource();
    check();
  }

  // 처음 고를 티켓: 저장된 검사가 통과이고 '틀리게 바꿔 보기'가 모두 듣는 첫 초안
  function firstTicket() {
    var candidates = D.examples().close.candidates;
    var fit = checks().filter(function (c) {
      return c.passed && cfg().mutations.every(function (m) {
        return !D.mutateText(c.text, m, candidates, SEPARATOR).reason;
      });
    });
    return (fit[0] || checks()[0]).request_id;
  }

  function renderDomain(domain) {
    D.byId("close-lead").textContent = domain.close.lead;
    D.byId("close-ticket-label").textContent = domain.close.ticketLabel;
    D.byId("close-text-label").textContent = domain.close.textLabel;
    var sourceLabel = D.byId("close-source-label");
    sourceLabel.textContent = "";
    D.textWithIds(sourceLabel, domain.close.sourceLabel);
    var select = D.byId("close-ticket");
    select.textContent = "";
    checks().forEach(function (c) {
      var option = D.el("option", "", c.request_id + " (초안 " + (c.passed ? "통과" : "걸림") + ")");
      option.value = c.request_id;
      select.appendChild(option);
    });
    renderMutations();
    pick(firstTicket());
  }

  D.initCloseTab = function () {
    D.byId("close-ticket").addEventListener("change", function (e) { pick(e.target.value); });
    area().addEventListener("input", schedule);
    D.onDomain(renderDomain);
    D.onReady(function () { if (box().getAttribute("data-source") === "stored") check(); });
  };
})(Demo);
