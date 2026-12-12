// '파이프라인': 초안 → 판정 → 검사 → 실행을 브라우저 안 사본 두 개(검사 넣음, 검사 없음)에서 돌린다.
// 두 단추 모두 같은 Python 실행(run)을 부르고, 고른 쪽의 건별 흐름을 보인다. 틀린 실행 수를 나란히 둔다.
(function (D) {
  "use strict";

  var DONE_TEXT = { closed: "닫힘", approved: "승인됨", rejected: "반려됨" };

  function box() { return D.byId("pipeline-result"); }
  function words() { return D.current().pipeline; }

  function failureText(list) {
    var names = D.current().failureLabels;
    return list.map(function (k) { return names[k] || k; }).join(", ");
  }

  function scoreLine(target, summary, mode) {
    var p = D.el("p", "score");
    [["checked", "검사 넣고 실행", summary.post_check.wrong_executions, summary.executed],
     ["unchecked", "검사 없이 실행", summary.without_check.wrong_executions, summary.without_check.executed]]
      .forEach(function (s, i) {
        var part = D.el("span", "dot " + (s[2] === 0 ? "ok" : "bad"),
          s[1] + ": 실행 " + s[3] + "건 중 틀린 실행 " + s[2] + "건");
        part.setAttribute("data-mode", s[0]);
        if (i) p.appendChild(D.el("br"));
        p.appendChild(part);
        if (s[0] === mode) {
          part.className += " chosen";
          p.appendChild(D.el("span", "now", "지금 보는 결과"));
        }
      });
    target.appendChild(p);
  }

  function steps(row, mode) {
    var w = words();
    var verdict = (w.verdictLabels[row.verdict] || row.verdict) + (row.reasons.length ? "(" +
      row.reasons.map(function (k) { return w.reasonLabels[k] || k; }).join(", ") + ")" : "");
    var check, run;
    if (mode === "checked") {
      check = row.check_passed === null ? { text: "검사 안 함", cls: "" }
        : { text: row.check_passed ? "검사 통과" : "검사 걸림", cls: row.check_passed ? "ok" : "bad" };
      run = row.executed ? { text: "실행: " + (DONE_TEXT[row.stored_status] || row.stored_status), cls: "" }
        : { text: "실행 안 함", cls: "" };
    } else {
      check = { text: "검사 없음", cls: "" };
      var wrong = (row.without_check_failures || []).length > 0;
      run = !row.without_check_executed ? { text: "실행 안 함", cls: "" }
        : { text: wrong ? "틀린 실행" : "맞는 실행", cls: wrong ? "bad" : "ok" };
    }
    return [{ text: verdict, cls: "" }, check, run];
  }

  function detail(row, mode, drafts) {
    var box = D.el("div", "case-detail");
    box.appendChild(D.el("p", "call-label", words().draftWord));
    box.appendChild(D.codeBlock(drafts[row.request_id] || "—"));
    var failures = mode === "checked" ? row.check_failures : row.without_check_failures;
    if (failures && failures.length) {
      box.appendChild(D.el("p", "bad", (mode === "checked" ? "검사에서 걸린 곳: " : "검사 없이 실행되어 틀리게 저장된 곳: ") +
        failureText(failures)));
    } else if (row.reasons.length) {
      box.appendChild(D.el("p", "", "판정이 보류라 실행 대상에서 빠졌다."));
    } else {
      box.appendChild(D.el("p", "ok", "원자료와 맞는다."));
    }
    return box;
  }

  function draftTexts() {
    var source = JSON.parse(D.repoFile(words().source))[words().draftTable];
    var out = {};
    source.forEach(function (d) { out[d.request_id] = d.draft_text; });
    return out;
  }

  function render(reply, mode) {
    return function (target) {
      scoreLine(target, reply.summary, mode);
      var list = D.el("ul", "cases");
      list.setAttribute("aria-label", "건별 흐름");
      var drafts = draftTexts();
      reply.rows.forEach(function (row) {
        var li = D.el("li");
        var b = D.el("button");
        b.type = "button";
        b.setAttribute("aria-expanded", "false");
        b.setAttribute("data-case", row.request_id);
        b.appendChild(D.el("span", "case-id", row.request_id));
        steps(row, mode).forEach(function (s) { b.appendChild(D.el("span", "step " + (s.cls ? "dot " + s.cls : ""), s.text)); });
        b.addEventListener("click", function () {
          var open = b.getAttribute("aria-expanded") === "true";
          b.setAttribute("aria-expanded", open ? "false" : "true");
          if (open) li.removeChild(li.lastChild); else li.appendChild(detail(row, mode, drafts));
        });
        li.appendChild(b);
        list.appendChild(li);
      });
      target.appendChild(list);
      target.appendChild(D.rawBlock(reply));
    };
  }

  // 두 단추 가운데 지금 보이는 결과를 낸 쪽을 눌린 상태로 둔다(mode가 null이면 둘 다 안 눌림).
  function press(mode) {
    ["checked", "unchecked"].forEach(function (m) {
      D.byId("pipeline-" + m).setAttribute("aria-pressed", m === mode ? "true" : "false");
    });
    if (mode) box().setAttribute("data-mode", mode); else box().removeAttribute("data-mode");
  }

  function run(mode) {
    var module = words().module;
    press(mode);
    D.runInto(box(), async function () { return render(await D.callPython(module, "run"), mode); });
  }

  // 단추를 누르기 전 첫 화면: 두 실행의 요약 줄만 보인다.
  function overview(summary) {
    return function (target) {
      scoreLine(target, summary, null);
      target.appendChild(D.el("p", "aside", words().draftWord + " " + summary.drafts + "건. 단추를 누르면 건별 흐름이 보인다."));
    };
  }

  // 실행 환경이 준비된 뒤 이 탭을 보면, 저장된 첫 요약을 실제 실행 결과로 바꾼다.
  function liveIfStored() {
    if (!D.isReady() || D.currentTab() !== "pipeline" || box().getAttribute("data-source") !== "stored") return;
    var module = words().module;
    D.runInto(box(), async function () {
      var reply = await D.callPython(module, "run");
      return function (target) { overview(reply.summary)(target); target.appendChild(D.rawBlock(reply)); };
    });
  }

  function renderDomain(domain) {
    D.byId("pipeline-lead").textContent = domain.pipeline.lead;
    press(null);
    D.showStored(box(), overview(D.domainData().pipeline));
    liveIfStored();
  }

  D.initPipelineTab = function () {
    D.byId("pipeline-checked").addEventListener("click", function () { run("checked"); });
    D.byId("pipeline-unchecked").addEventListener("click", function () { run("unchecked"); });
    D.onDomain(renderDomain);
    D.onReady(liveIfStored);
    D.onTab(liveIfStored);
  };
})(Demo);
