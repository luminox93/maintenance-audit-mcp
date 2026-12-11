"""데모 페이지가 브라우저 안에서 부르는 Python 연결 모듈(docs/page/py)을 이 컴퓨터에서 그대로 부른다.

사용(다른 스크립트에서): run_calls([["demo_close", "check_text", "T-0001", "문구"], ...]) → 결과 목록.
새 하위 프로세스 하나에서 임시 폴더에 고정 파일로 데이터베이스를 만들고(브라우저와 같은 setup),
부름을 차례로 돌린다. 앞 부름이 만든 사본은 뒤 부름에 남는다(브라우저 한 탭과 같다).
하위 프로세스를 쓰므로 부르는 쪽의 환경 변수·모듈 상태는 바뀌지 않는다.
"""

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BRIDGE_DIR = REPO_ROOT / "docs" / "page" / "py"
FIXTURE_FILES = ("data/fixtures/source.json", "data/fixtures/maintenance_sheet.csv",
                 "data/fixtures/listing/source.json")


def run_calls(calls):
    """calls: [[모듈, 함수, 인자...]]. 돌려줌: 부름마다 JSON을 읽은 값."""
    done = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve())],
                          input=json.dumps(calls, ensure_ascii=False), capture_output=True,
                          text=True, encoding="utf-8", check=False)
    if done.returncode:
        raise RuntimeError(f"연결 모듈 실행 실패:\n{done.stderr}")
    return json.loads(done.stdout)


def _child():
    import importlib
    import shutil
    import tempfile

    sys.path[:0] = [str(REPO_ROOT / "src"), str(BRIDGE_DIR)]
    calls = json.loads(sys.stdin.read())
    root = Path(tempfile.mkdtemp(prefix="page-python-"))
    try:
        for relative in FIXTURE_FILES:
            (root / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO_ROOT / relative, root / relative)
        importlib.import_module("demo_runtime").setup(str(root))
        out = []
        for module, name, *args in calls:
            out.append(json.loads(getattr(importlib.import_module(module), name)(*args)))
        sys.stdout.write(json.dumps(out, ensure_ascii=False))
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    _child()
