# 따라 하기 한 쪽

**결론:** 처음 보는 사람이 설치 → 생성 → 시험 → 시연 → MCP 클라이언트 연결 순서로 약 5분 안에 따라 할 수 있다(추정). 파이썬 3.11 이상이 필요하다. 아래 명령은 모두 저장소 폴더에서 실행한다.

## 1. 설치

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

성공 표시: 마지막 줄에 `Successfully installed`가 나온다.

## 2. 가짜 자료 생성

```bash
python data/generate.py
```

성공 표시: 아홉 줄이 나온다. `equipment: 10`, `maintenance_request: 40`, `part: 15`, `maintenance_record: 60`, `correction: 3`, `part_movement: 35`, `part_request: 12`, `close_draft: 12`, `sheet_row: 60`. seed 값이 고정이라 매번 같다.

## 3. 시험

```bash
pytest
```

성공 표시: `57 passed, 1 deselected`. 빠진 1개는 헤드리스 크롬과 인터넷이 필요한 데모 페이지 확인이다. 따로 돌리려면 `pytest -m browser`를 쓴다.

## 4. 시연

```bash
python scripts/demo_client.py
```

첫 줄에 `도구 6개: robot_history, part_location, open_issues, recurrence_check, find_mismatch, waiting_parts`가 나오고, 질문 q1~q6의 표가 이어진다. 파이프라인 결과는 아래 명령으로 본다.

```bash
python -m maintenance_audit.pipeline.run
```

성공 표시: `"executed": 5`와 `"wrong_executions": 0`이 나온다.

SQL 질의 하나를 직접 돌리려면 아래를 쓴다. `:window_days`는 재발 기간(일)이다.

```bash
sqlite3 data/maintenance.db ".parameter set :window_days 10" ".read sql/queries/03_recurrence.sql"
```

막대 그림은 `python scripts/plot_recurrence.py`로 `docs/media/recurrence.svg`를 다시 만든다.

### 데모 페이지

브라우저에서 `docs/index.html`을 연다. 저장된 결과는 바로 보인다. "실행 환경 켜기"를 누르면 브라우저 안 Python(Pyodide)이 저장소의 같은 코드로 실험대(도구 6개, SQL, 닫는 문구 검사, 파이프라인)를 돌린다. 인터넷이 필요하다. 받지 못하면 화면에 그 사실이 나오고 저장된 결과 보기만 남는다.

페이지 조각(`docs/page/`)이나 페이지 안에 넣는 저장소 파일(도구·파이프라인·생성기 코드, SQL, 고정 파일)을 고쳤으면 아래 명령으로 페이지를 다시 만든다. 다시 만들지 않으면 `tests/test_demo_page.py`가 잡는다.

```bash
python scripts/build_demo_page.py
python scripts/check_demo_page.py
```

성공 표시: 두 번째 명령의 끝 줄이 `끝에서 끝 확인: 통과 38, 실패 0`이다. 헤드리스 크롬이 없으면 환경 변수 `CHROME_PATH`에 크롬 실행 파일 경로를 넣는다.

## 5. MCP 클라이언트에 붙이기

1. `docs/mcp-client-config.example.json`을 복사한다.
2. `/path/to/maintenance-audit-mcp`를 저장소의 절대 경로로 바꾼다. `command`는 `.venv/bin/python`의 절대 경로다.
3. 클라이언트의 MCP 서버 설정에 붙여 넣고 클라이언트를 다시 시작한다.
4. 클라이언트에서 "R-003 장비는 어떤 정비를 받았나?"를 묻는다. 클라이언트가 `robot_history`를 부르고 정비 7행을 답해야 한다.

서버를 직접 띄우는 명령은 `python -m maintenance_audit.server`다. 서버는 표준 입출력(stdio)으로 통신하므로 단독 실행하면 입력을 기다린다.

## 문제가 생기면

| 증상 | 확인할 것 |
|---|---|
| 시연 명령이 "도구 호출 실패"로 끝남 | 2단계를 실행했는지(시험은 자체 데이터베이스를 만들어 쓴다) |
| 클라이언트에 도구가 안 보임 | 설정의 경로가 절대 경로인지, `.venv`의 파이썬을 가리키는지 |
| 파이썬 버전 오류 | `python3 --version`이 3.11 이상인지 |
| 데모 페이지에 "실행 환경을 받지 못했다"가 나옴 | 인터넷 연결, 회사망이 바깥 CDN 주소를 막는지 |
