// '더 보기' 탭과 막대의 고정 글: 두 분야 대응 표, seed 값, 넣은 저장소 파일 수.
(function (D) {
  "use strict";

  // 두 분야가 같은 틀로 짜여 있음을 보이는 대응 표. 두 열 모두 저장소에 있는 실제 코드다.
  var PAIR_ROWS = [
    ["장비", "상품"],
    ["정비 요청", "검수 요청"],
    ["정비 기록·정정(고치지 않고 정정 행을 더함)", "검수 기록·정정(고치지 않고 정정 행을 더함)"],
    ["정비 시트 ↔ 정비 요청 어긋남 4종", "운영 시트 ↔ 검수 요청 어긋남 4종"],
    ["부품 신청 대기 날 수", "보완 서류 대기 날 수"],
    ["같은 장비·같은 증상 재발", "같은 공급사·같은 반려 사유 반복"],
    ["닫는 문구 초안", "승인·반려 사유 문구 초안"],
    ["판정: 닫음·보류", "판정: 승인·반려·보류"],
    ["독립 검사: 문구의 장비·증상·조치·부품·날짜를 원자료와 대조",
     "독립 검사: 문구의 상품·품목군·결정·사유·서류를 상품·규칙표·서류 원자료와 대조"],
    ["사후 검사: 실행 뒤 저장된 값을 다시 읽음", "사후 검사: 실행 뒤 저장된 값을 다시 읽음"],
    ["읽기 전용 MCP 도구 6개", "읽기 전용 MCP 도구 6개(같은 서버)"]
  ];

  // data-bind="경로"는 정비 기록 결과 요약(demo_results.json)에서 읽는다.
  function bindNumbers() {
    document.querySelectorAll("[data-bind]").forEach(function (node) {
      var value = D.pick(D.domainData("maintenance"), node.getAttribute("data-bind"));
      node.textContent = value === undefined ? "?" : String(value);
    });
  }

  D.initMore = function () {
    bindNumbers();
    D.byId("repo-file-count").textContent = String(Object.keys(D.block("repo-files")).length);
    D.buildTable(D.byId("pair-table"),
      [{ label: "정비 기록" }, { label: "상품 정보 검수" }],
      PAIR_ROWS.map(function (r) { return [{ text: r[0], cls: "wrap" }, { text: r[1], cls: "wrap" }]; }));
  };
})(Demo);
