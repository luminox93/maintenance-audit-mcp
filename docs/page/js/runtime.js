// 실행 환경: 페이지를 열면 판 번호를 고정한 Pyodide(브라우저 안 Python)를 저절로 받고,
// 페이지에 넣은 저장소 파일을 가상 파일 시스템에 풀어 같은 Python 코드를 부른다.
// 받는 동안·받지 못했을 때는 각 탭이 저장된 결과를 보인다. 상태는 막대의 점과 글자로만 보인다.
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
  var readyListeners = [];

  var ELAPSED_TICK_MS = 1000;
  var elapsedTimer = null;

  function setStatus(state, text) {
    document.documentElement.setAttribute("data-runtime", state);
    D.byId("runtime-status").textContent = text;
    if (state !== "loading") stopElapsed();
  }

  // 받는 동안 지난 시간을 초 단위로 보인다. 읽어 주기 영역(runtime-status) 밖이라 매초 읽히지 않는다.
  function startElapsed() {
    var out = D.byId("runtime-elapsed");
    out.textContent = "· 지난 시간 0초";
    elapsedTimer = setInterval(function () { out.textContent = "· 지난 시간 " + Math.floor(Number(seconds())) + "초"; }, ELAPSED_TICK_MS);
  }

  function stopElapsed() {
    if (elapsedTimer !== null) clearInterval(elapsedTimer);
    elapsedTimer = null;
    D.byId("runtime-elapsed").textContent = "";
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
    var files = D.block("repo-files");
    Object.keys(files).forEach(function (path) {
      var full = REPO_ROOT + "/" + path;
      py.FS.mkdirTree(full.slice(0, full.lastIndexOf("/")));
      py.FS.writeFile(full, files[path]);
    });
  }

  function seconds() { return ((performance.now() - startedAt) / 1000).toFixed(1); }

  async function boot() {
    startedAt = performance.now();
    setStatus("loading", "실행 환경 받는 중. 그동안 저장된 결과를 보인다");
    startElapsed();
    if (typeof window.loadPyodide !== "function") await loadScript(PYODIDE_INDEX_URL + "pyodide.js");
    var py = await window.loadPyodide({ indexURL: PYODIDE_INDEX_URL });
    await py.loadPackage("sqlite3", { messageCallback: function () {} });
    writeRepoFiles(py);
    py.runPython("import sys\nsys.path.insert(0, " + JSON.stringify(BRIDGE_DIR) + ")");
    var info = JSON.parse(py.pyimport("demo_runtime").setup(REPO_ROOT));
    pyodide = py;
    var took = seconds();
    document.documentElement.setAttribute("data-runtime-seconds", took);
    document.documentElement.setAttribute("data-runtime-python", info.python);
    setStatus("ready", "실행 준비됨 " + took + "초");
    readyListeners.forEach(function (fn) { fn(); });
    return py;
  }

  D.isReady = function () { return pyodide !== null; };
  D.onReady = function (fn) { readyListeners.push(fn); };

  // 처음 부르면 받기 시작하고, 그 뒤로는 같은 약속을 돌려준다. 실패하면 다시 받지 않는다(저장된 결과 보기).
  D.ensureRuntime = function () {
    if (!pending) {
      pending = boot().catch(function (err) {
        setStatus("failed", "실행 환경을 받지 못했다. 저장된 결과만 보인다");
        document.documentElement.setAttribute("data-runtime-error", err && err.message ? err.message : String(err));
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

  // 결과 칸 공통: busy로 두고 일을 돌린 뒤 done으로 둔다. 뒤에 시작한 일이 있으면 앞 결과는 버린다.
  D.runInto = async function (box, work, waitingText) {
    var ticket = String(Number(box.getAttribute("data-run") || 0) + 1);
    box.setAttribute("data-run", ticket);
    D.setState(box, "busy");
    if (!D.isReady()) {
      box.textContent = "";
      box.appendChild(D.el("p", "waiting", waitingText || "실행 환경을 받는 중이다. 준비되면 바로 돌린다."));
    }
    var render;
    try {
      var started = performance.now();
      render = await work();
      var ms = Math.round(performance.now() - started);
      if (box.getAttribute("data-run") !== ticket) return;
      box.textContent = "";
      box.setAttribute("data-source", "live");
      box.appendChild(D.el("p", "source-tag", "브라우저 안 Python 실행 · " + ms + " ms"));
      render(box);
    } catch (err) {
      if (box.getAttribute("data-run") !== ticket) return;
      box.textContent = "";
      box.appendChild(D.el("p", "bad", D.isReady() ? "실행 중 오류: " + (err && err.message ? err.message : err)
        : "실행 환경이 없어 돌리지 못했다. 저장된 결과만 볼 수 있다."));
    }
    D.setState(box, "done");
  };

  // 저장된 결과를 결과 칸에 그린다(실행 환경 없이).
  D.showStored = function (box, render) {
    box.setAttribute("data-run", String(Number(box.getAttribute("data-run") || 0) + 1));
    box.textContent = "";
    box.setAttribute("data-source", "stored");
    box.appendChild(D.el("p", "source-tag", "저장된 결과 (만들기 스크립트가 같은 Python 함수로 미리 돌린 값)"));
    render(box);
    D.setState(box, "done");
  };

  D.initRuntime = function () {
    setStatus("off", "실행 환경 준비 전");
  };
})(Demo);
