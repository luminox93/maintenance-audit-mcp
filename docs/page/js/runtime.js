// 실행 환경: 판 번호를 고정한 Pyodide(브라우저 안 Python)를 받고, 페이지에 넣은 저장소 파일을
// 가상 파일 시스템에 풀어 같은 Python 코드를 부른다. 받지 못하면 저장된 결과 보기로 내려간다.
(function (D) {
  "use strict";

  // 바깥 자원은 이 주소 하나뿐이다. 판 번호를 바꾸면 무결성 해시도 같이 바꾼다.
  var PYODIDE_INDEX_URL = "https://cdn.jsdelivr.net/pyodide/v0.29.3/full/";
  var PYODIDE_INTEGRITY = "sha384-Hcsv6LxK5rH9vVB+a/+cLJZR3kIIM2Y851r6waxy+9JInvSROiD1bTMk748pYdat";
  var REPO_ROOT = "/repo";
  var BRIDGE_DIR = REPO_ROOT + "/docs/page/py";

  var pending = null;
  var pyodide = null;
  var startedAt = 0;

  function setStatus(state, text) {
    document.documentElement.setAttribute("data-runtime", state);
    var status = D.byId("runtime-status");
    if (status) status.textContent = text;
    var button = D.byId("runtime-start");
    if (button) button.disabled = state === "loading" || state === "ready";
  }

  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var script = document.createElement("script");
      script.src = src;
      script.integrity = PYODIDE_INTEGRITY;
      script.crossOrigin = "anonymous";
      script.onload = resolve;
      script.onerror = function () { reject(new Error("pyodide.js를 받지 못했다")); };
      document.head.appendChild(script);
    });
  }

  function writeRepoFiles(py) {
    var files = JSON.parse(D.byId("repo-files").textContent);
    Object.keys(files).forEach(function (path) {
      var full = REPO_ROOT + "/" + path;
      py.FS.mkdirTree(full.slice(0, full.lastIndexOf("/")));
      py.FS.writeFile(full, files[path]);
    });
    return Object.keys(files).length;
  }

  function seconds() { return ((performance.now() - startedAt) / 1000).toFixed(1); }

  async function boot() {
    startedAt = performance.now();
    setStatus("loading", "1/4 Pyodide 받는 중…");
    if (typeof window.loadPyodide !== "function") await loadScript(PYODIDE_INDEX_URL + "pyodide.js");
    var py = await window.loadPyodide({ indexURL: PYODIDE_INDEX_URL });
    setStatus("loading", "2/4 sqlite3 꾸러미 받는 중… (" + seconds() + "초)");
    await py.loadPackage("sqlite3", { messageCallback: function () {} });
    setStatus("loading", "3/4 저장소 파일 넣는 중…");
    var count = writeRepoFiles(py);
    py.runPython("import sys\nsys.path.insert(0, " + JSON.stringify(BRIDGE_DIR) + ")");
    setStatus("loading", "4/4 고정 파일로 데이터베이스 만드는 중…");
    var info = JSON.parse(py.pyimport("demo_runtime").setup(REPO_ROOT));
    pyodide = py;
    var took = seconds();
    document.documentElement.setAttribute("data-runtime-seconds", took);
    setStatus("ready", "준비됨: " + took + "초. 저장소 파일 " + count + "개, Python " + info.python +
      ", SQLite " + info.sqlite + ".");
    return py;
  }

  // 처음 부르면 받기 시작하고, 그 뒤로는 같은 약속을 돌려준다.
  D.ensureRuntime = function () {
    if (!pending) {
      pending = boot().catch(function (err) {
        pending = null; // 다시 누르면 다시 받아 본다
        setStatus("failed", "실행 환경을 받지 못했다(" + (err && err.message ? err.message : err) +
          "). 오프라인일 수 있다. 실험대는 쓸 수 없고, 1절과 5절의 저장된 결과 보기는 그대로 볼 수 있다.");
        throw err;
      });
    }
    return pending;
  };

  // Python 연결 모듈의 함수를 불러 JSON 결과를 객체로 돌려준다.
  D.callPython = async function (moduleName, fnName) {
    var args = Array.prototype.slice.call(arguments, 2);
    await D.ensureRuntime();
    var fn = pyodide.pyimport(moduleName)[fnName];
    try {
      return JSON.parse(fn.apply(null, args));
    } finally {
      fn.destroy();
    }
  };

  // 실험대 단추 공통: 결과 칸을 busy로 두고 일을 돌린 뒤 done으로 둔다. 환경 실패는 칸에 밝힌다.
  D.runInto = async function (box, work) {
    D.setState(box, "busy");
    box.textContent = "";
    box.appendChild(D.el("p", "aside", "실행 중…"));
    try {
      var result = await work();
      box.textContent = "";
      result(box);
    } catch (err) {
      box.textContent = "";
      var failed = document.documentElement.getAttribute("data-runtime") === "failed";
      box.appendChild(D.el("p", "bad", failed ? "실행 환경이 없어 돌리지 못했다. 저장된 결과 보기를 쓴다."
        : "실행 중 오류: " + (err && err.message ? err.message : err)));
    }
    D.setState(box, "done");
  };

  D.initRuntime = function () {
    setStatus("off", "꺼짐. 단추를 누르거나 실험대에서 처음 실행하면 받기 시작한다(압축 기준 약 6 MB).");
    D.byId("runtime-start").addEventListener("click", function () {
      D.ensureRuntime().catch(function () {});
    });
  };
})(Demo);
