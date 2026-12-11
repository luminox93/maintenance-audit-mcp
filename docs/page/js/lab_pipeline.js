// 파이프라인 실행: 판정 → 검사 → 실행 → 사후 검사를 브라우저 안 복사본에서 돌리고 건별로 보인다.
(function (D) {
  "use strict";

  var REASON_LABELS = { recurrence: "재발", waiting_part: "부품 대기" };

  function failuresText(list) {
    if (list === null || list === undefined) return "—";
    if (!list.length) return "맞음";
    return list.map(function (k) { return (D.FAILURE_LABELS[k] || k) + " 틀림(" + k + ")"; }).join(", ");
  }

  function rowCells(r) {
    var reasons = r.reasons.map(function (k) { return REASON_LABELS[k] || k; }).join(", ");
    var check = r.check_passed === null ? { text: "—", cls: "empty" }
      : { text: r.check_passed ? "통과" : "걸림: " + failuresText(r.check_failures),
          cls: "dot " + (r.check_passed ? "ok" : "bad") };
    var without = !r.without_check_executed ? { text: "실행 안 함", cls: "empty" }
      : { text: r.without_check_failures.length ? "틀린 실행: " + failuresText(r.without_check_failures) : "맞는 실행",
          cls: "dot " + (r.without_check_failures.length ? "bad" : "ok") };
    return [
      { text: r.request_id },
      { text: r.verdict === "close" ? "닫음 (close)" : "보류 (hold)" },
      { text: reasons || "—", cls: reasons ? "" : "empty" },
      check,
      { text: r.executed ? "실행함" : "실행 안 함", cls: r.executed ? "" : "empty" },
      D.formatValue(r.stored_status),
      without
    ];
  }

  function show(reply) {
    return function (box) {
      box.appendChild(D.el("p", "call-label", "브라우저 안 실행 · 기준일 " + reply.as_of +
        " · 걸린 시간 " + reply.elapsed_ms + " ms · 두 번째 판정기 꺼짐"));
      var flow = D.el("ol", "flow");
      flow.id = "pipeline-live-flow";
      box.appendChild(flow);
      box.appendChild(D.el("h4", "", "검사 없이 실행했다면 (브라우저 안 두 번째 복사본)"));
      var compareWrap = D.el("div", "scroll");
      var compare = D.el("table");
      compare.id = "pipeline-live-compare";
      compareWrap.appendChild(compare);
      box.appendChild(compareWrap);
      D.renderPipelineSummary(reply.summary, { flow: flow.id, compare: compare.id });
      box.appendChild(D.el("h4", "", "건별 결과 (초안 " + reply.rows.length + "건)"));
      var wrap = D.el("div", "scroll");
      var table = D.el("table");
      table.setAttribute("aria-label", "파이프라인 건별 결과");
      D.buildTable(table, [{ label: "정비 요청 번호" }, { label: "판정" }, { label: "보류 이유" },
        { label: "독립 검사" }, { label: "실행(검사 뒤)" }, { label: "복사본 상태" },
        { label: "검사 없이 실행했다면" }], reply.rows.map(rowCells));
      wrap.appendChild(table);
      box.appendChild(wrap);
      box.appendChild(D.rawBlock(reply));
    };
  }

  D.initPipelineLab = function () {
    var box = D.byId("pipeline-live");
    D.byId("pipeline-run").addEventListener("click", function () {
      D.runInto(box, async function () { return show(await D.callPython("demo_pipeline", "run")); });
    });
    D.byId("pipeline-reset").addEventListener("click", function () {
      D.runInto(box, async function () {
        var reply = await D.callPython("demo_pipeline", "reset");
        return function (target) {
          target.appendChild(D.el("p", "aside", reply.removed.length
            ? "복사본 " + reply.removed.join(", ") + "를 지웠다. 원본 데이터베이스는 그대로다."
            : "지울 복사본이 없다. 원본 데이터베이스는 그대로다."));
          target.appendChild(D.rawBlock(reply));
        };
      });
    });
  };
})(Demo);
