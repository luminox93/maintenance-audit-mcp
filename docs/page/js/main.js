// 조립만 한다: 탭과 분야 고르기를 달고, 첫 분야를 그린 뒤 실행 환경을 저절로 받기 시작한다.
(function (D) {
  "use strict";
  try {
    D.initDomain();
    D.initRuntime();
    D.initTabs();
    D.initCloseTab();
    D.initAskTab();
    D.initLedgerTab();
    D.initPipelineTab();
    D.initSqlTab();
    D.initEvalSweep();
    D.initEvalSection();
    D.initSecondOpinion();
    D.initMore();
    D.applyDomain();
    document.documentElement.setAttribute("data-ready", "yes");
  } catch (err) {
    var main = document.querySelector("main");
    main.insertBefore(D.el("p", "bad", "데모 자료를 읽지 못했다: " + err.message), main.firstChild);
    throw err;
  }
  D.ensureRuntime().catch(function () {});
})(Demo);
