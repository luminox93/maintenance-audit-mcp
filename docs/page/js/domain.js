// 분야 고르기: 정비 기록 ↔ 상품 정보 검수. 고르면 각 탭에 알린다. 페이지 안 JSON 블록 읽기도 맡는다.
(function (D) {
  "use strict";

  var listeners = [];
  var cache = {};

  D.domainId = "maintenance";
  D.current = function () { return D.DOMAINS[D.domainId]; };

  // 페이지 안 JSON 블록(script type=application/json)을 한 번만 읽는다.
  D.block = function (id) {
    if (!cache[id]) cache[id] = JSON.parse(D.byId(id).textContent);
    return cache[id];
  };

  // 분야의 결과 요약(demo_results.json)
  D.domainData = function (id) { return D.block(D.DOMAINS[id || D.domainId].dataId); };

  // 만들기 스크립트가 같은 Python 함수로 미리 돌려 둔 저장된 결과(page_examples)
  D.examples = function (id) { return D.block("page-examples")[id || D.domainId]; };

  // 페이지에 넣은 저장소 파일 하나(표시용 원자료를 읽을 때만 쓴다)
  D.repoFile = function (path) { return D.block("repo-files")[path]; };

  D.label = function (key) {
    return D.current().columnLabels[key] || D.COLUMN_LABELS[key] || key;
  };

  D.valueLabel = function (text) {
    return D.current().valueLabels[text] || D.VALUE_LABELS[text];
  };

  D.onDomain = function (fn) { listeners.push(fn); };

  function apply() {
    document.documentElement.setAttribute("data-domain", D.domainId);
    listeners.forEach(function (fn) { fn(D.current()); });
  }

  D.initDomain = function () {
    document.querySelectorAll('input[name="domain"]').forEach(function (input) {
      input.checked = input.value === D.domainId;
      input.addEventListener("change", function () {
        if (!input.checked || input.value === D.domainId) return;
        D.domainId = input.value;
        apply();
      });
    });
  };

  // 탭을 모두 단 뒤 한 번 부른다.
  D.applyDomain = apply;
})(Demo);
