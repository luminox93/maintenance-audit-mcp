// 분야 고르기: 정비 기록 ↔ 상품 정보 검수. 고르면 제목·안내 글을 바꾸고 각 실험대에 알린다.
(function (D) {
  "use strict";

  var listeners = [];
  var cache = {};

  D.domainId = "maintenance";
  D.current = function () { return D.DOMAINS[D.domainId]; };

  // 분야의 결과 요약(demo_results.json)을 페이지 안 JSON 블록에서 읽는다.
  D.domainData = function (id) {
    var cfg = D.DOMAINS[id || D.domainId];
    if (!cache[cfg.id]) cache[cfg.id] = JSON.parse(D.byId(cfg.dataId).textContent);
    return cache[cfg.id];
  };

  D.label = function (key) {
    return D.current().columnLabels[key] || D.COLUMN_LABELS[key] || key;
  };

  D.valueLabel = function (text) {
    return D.current().valueLabels[text] || D.VALUE_LABELS[text];
  };

  D.onDomain = function (fn) { listeners.push(fn); };

  function apply() {
    var cfg = D.current();
    document.documentElement.setAttribute("data-domain", cfg.id);
    Object.keys(cfg.titles).forEach(function (id) { D.byId(id).textContent = cfg.titles[id]; });
    Object.keys(cfg.asides).forEach(function (id) { D.byId(id).textContent = cfg.asides[id]; });
    D.byId("domain-note").textContent = cfg.note(D.domainData().counts);
    var list = D.byId("mismatch-kinds");
    list.textContent = "";
    cfg.mismatchKinds.forEach(function (kind) {
      var option = D.el("option");
      option.value = kind;
      list.appendChild(option);
    });
    listeners.forEach(function (fn) { fn(cfg); });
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

  // 실험대를 모두 단 뒤 한 번 부른다.
  D.applyDomain = apply;
})(Demo);
