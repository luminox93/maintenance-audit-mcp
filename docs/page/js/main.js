// 조립만 한다: 분야 고르기를 달고, 실험대 단추를 단 뒤 첫 분야를 그린다. Pyodide는 사용자가 켤 때 받는다.
(function (D) {
  "use strict";
  try {
    D.initDomain();
    D.initStored();
    D.initRuntime();
    D.initToolLab();
    D.initSqlLab();
    D.initCloseLab();
    D.initPipelineLab();
    D.initSecondOpinion();
    D.initEvalSection();
    D.applyDomain();
    document.documentElement.setAttribute("data-ready", "yes");
  } catch (err) {
    var main = document.querySelector("main");
    main.insertBefore(D.el("p", "bad", "데모 자료를 읽지 못했다: " + err.message), main.firstChild);
    throw err;
  }
})(Demo);
