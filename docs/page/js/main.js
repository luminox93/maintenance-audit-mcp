// 조립만 한다: 저장된 결과를 먼저 그리고, 실험대 단추를 단다. Pyodide는 사용자가 켤 때 받는다.
(function (D) {
  "use strict";
  try {
    var stored = D.initStored();
    D.initRuntime();
    D.initToolLab(stored);
    D.initSqlLab(stored);
    D.initCloseLab();
    D.initPipelineLab();
    document.documentElement.setAttribute("data-ready", "yes");
  } catch (err) {
    var main = document.querySelector("main");
    main.insertBefore(D.el("p", "bad", "데모 자료를 읽지 못했다: " + err.message), main.firstChild);
    throw err;
  }
})(Demo);
