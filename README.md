# maintenance-audit-mcp

**결론:** 가짜 정비 기록 10대 장비·40건 요청을 읽기 전용 MCP 서버 도구 6개로 조회하고, 닫는 문구 초안 12건을 판정·독립 검사로 걸러 틀린 문구 5건의 실행을 막는 예제 저장소다. SQL, Python, MCP 사례를 한 저장소에서 `pytest` 한 줄로 확인할 수 있다.

- **왜 만들었나(사실):** 정비 요청, 정비 시트, 부품 기록은 따로 쌓이고 서로 어긋난다. 닫는 문구도 손으로 쓰면 틀린다. 이 저장소는 그 문제를 가짜 자료로 다시 만들고, 규칙 판정과 독립 검사로 푼다.
- **자료의 성격(사실):** 모든 자료는 `data/generate.py`가 seed 값 `20250101`로 만든 가짜 자료다. 실제 현장 자료가 아니다. 실행할 때마다 같은 결과가 나온다.
- **결과(실행 결과):** 닫는 문구 초안 12건 중 판정이 10건을 닫기로 했고 2건을 보류했다. 독립 검사가 틀린 문구 5건을 잡았다. 검사를 통과한 5건만 실행했고, 사후 검사에서 틀린 실행은 0건이었다.

## 미리보기

브라우저에서 `docs/index.html`을 연다. 서버 없이 열리는 정적 페이지다(약 184 KB).

- 첫 화면은 저장된 결과(질문 6개 → 도구 호출 → 표 답, 파이프라인 요약)를 바로 보인다. 이 값은 `data/fixtures/demo_results.json`이다.
- "실행 환경 켜기"를 누르면 브라우저 안 Python(Pyodide, 판 번호 고정)이 저장소의 같은 Python 코드와 같은 SQL을 실행한다. 저장소 파일은 페이지 안에 들어 있다. 입력을 바꿔 도구 6개, 읽기 전용 SQL, 닫는 문구 검사, 파이프라인 전체를 직접 돌려 볼 수 있다.
- MCP 프로토콜(stdio 서버)은 브라우저에서 띄우지 않는다. 서버가 등록하는 도구 함수를 직접 부른다. 프로토콜까지는 아래 `scripts/demo_client.py`로 확인한다. 두 번째 판정기는 페이지에서 켜지 않는다.
- 바깥 자원은 판 번호를 고정한 Pyodide 주소 하나다(압축 기준 약 6 MB). 받지 못하면(오프라인 등) 저장된 결과 보기만 남고, 화면에 그 사실을 밝힌다.
- 끝에서 끝 확인: `python scripts/check_demo_page.py`가 헤드리스 크롬으로 페이지를 열어 실험대를 누르고, 결과가 `demo_results.json`·`planted.json`과 같은지 본다(38개 확인 통과, 콘솔 오류 0). 작성 환경에서 첫 실행 준비까지 1.6초 걸렸다(직접 잰 값, 인터넷 속도에 따라 다름).

터미널에서는 `scripts/demo_client.py`가 실제 MCP 클라이언트로 서버를 띄워 도구 6개를 부른다. 출력 일부(질문 q2):

```text
도구 6개: robot_history, part_location, open_issues, recurrence_check, find_mismatch, waiting_parts

[q2] part_location({'part_id': 'P-007'}) → 1행
part_id              | part_name            | location             | equipment_id         | moved_at
---------------------+----------------------+----------------------+----------------------+---------------------
P-007                | 바퀴 모터                | 장비 장착                | R-003                | 2025-01-26T15:40:00
```

## 요건 ↔ 저장소 위치

| 낱말 | 저장소 안 증거 | 확인 방법 |
|---|---|---|
| SQL | `sql/schema.sql`(표 9개·보기 3개·불변 트리거), `sql/queries/` 5개 | `sqlite3 data/maintenance.db ".parameter set :window_days 10" ".read sql/queries/03_recurrence.sql"` |
| Python | `data/generate.py`, `src/maintenance_audit/`, `tests/` | `pytest` |
| MCP | `src/maintenance_audit/server.py`, `tools/`의 도구 6개 | `python scripts/demo_client.py` |
| 검수 자동화 | `src/maintenance_audit/pipeline/` | 아래 전후 비교 표, `docs/close-pipeline.md` |
| 오류 패턴 분석 | 도구 `recurrence_check`·`find_mismatch`, `docs/media/recurrence.svg` | `python scripts/plot_recurrence.py` |
| 문서 전달 | `docs/ai-workflow.md`, `docs/close-pipeline.md` | 문서 읽기 |
| 교육 자료 | `docs/manual.md` | 문서대로 따라 하기 |

## 실행 3줄

```bash
pip install -e ".[dev]"
python data/generate.py
pytest
```

파이썬 3.11 이상이 필요하다. 처음이라면 `docs/manual.md`를 따른다. 실행 결과: `pytest`는 57개 시험이 통과한다. 헤드리스 크롬이 필요한 데모 페이지 확인 1개는 기본 실행에서 빠지고 `pytest -m browser`로 따로 돈다.

## 도구 6개 (모두 읽기 전용)

| 도구 | 묻는 것 | 데모 질문의 행 수 |
|---|---|---|
| `robot_history` | 장비 하나의 정비 이력 | 7 |
| `part_location` | 부품 하나의 현재 위치 | 1 |
| `open_issues` | 열린 정비 요청과 닫는 문구 초안 유무 | 16 |
| `recurrence_check` | 정비 뒤 N일 안에 같은 증상으로 다시 열린 요청 | 4 |
| `find_mismatch` | 정비 시트와 정비 요청의 어긋남 | 8 |
| `waiting_parts` | 기준일까지 받지 못한 부품 신청 | 4 |

재발 기간 `RECURRENCE_WINDOW_DAYS`는 `src/maintenance_audit/constants.py`의 기본값 10일이다. `recurrence_check`는 `window_days`로 바꿀 수 있다(1~60).

## 판정·검사 파이프라인 전후 비교

가짜 닫는 문구 초안 12건에 같은 판정을 적용한 결과다. 두 번째 열은 독립 검사 없이 판정이 닫기로 한 10건을 모두 실행한 경우다.

| 항목 | 검사 없이 실행 | 독립 검사 뒤 실행 |
|---|---|---|
| 판정이 닫기로 한 건수 | 10 | 10 |
| 실행한 건수 | 10 | 5 |
| 틀린 문구로 실행된 건수 | 5 | 0 |

일반 규칙: 실행 여부는 원자료를 다시 읽는 결정적 규칙이 정한다. 틀림 종류와 단계별 입력·출력은 `docs/close-pipeline.md`에 있다.

## 같은 구조를 상품 정보 검수로 옮기면 (추정)

아래 대응은 maintenance-audit-mcp의 구조를 다른 분야에 옮기면 어떻게 되는지에 대한 추정이다. 실행해 확인한 것이 아니다.

| maintenance-audit-mcp | 상품 정보 검수 |
|---|---|
| 정비 요청 | 상품 등록 건 |
| 닫는 문구 초안 5칸 | 등록 정보 항목 |
| 원자료(정비 요청·정비 기록) | 원본 상품 자료 |
| 판정: 재발·부품 대기로 보류 | 판정: 규칙에 걸리면 보류 |
| 독립 검사: 원자료를 다시 읽어 칸마다 견줌 | 독립 검사: 원본 자료를 다시 읽어 항목마다 견줌 |
| 실행: 닫기 | 실행: 등록 |
| 사후 검사 | 등록 뒤 저장값 재검사 |

## 두 번째 판정기 (선택, 기본 꺼짐)

환경 변수 `SECOND_OPINION_BASE_URL`에 주소를 넣으면 독립 검사 단계에서 두 번째 판정기가 돈다. 두 번째 판정기는 `POST /v1/systemone` 꼴의 yes/no(noul) 질문 하나를 보낸다. 공식 문서에 따르면 Jev는 이 꼴을 쓰고, 로컬 구현 Kev·Laya도 같은 꼴을 낸다고 한다(문서 확인, 설치·실행은 하지 않았다).

- 규칙 검사 결과는 바뀌지 않는다. 검사 결과에 참고 칸 `second_opinion`만 더한다.
- 호출이 실패하면 참고 칸 값이 `None`이고 규칙 검사 결과는 그대로다.
- 시험은 표준 라이브러리 가짜 로컬 서버로만 했다(`tests/test_second_opinion.py`). 실제 모델의 판정 결과는 이 저장소에 싣지 않았다.
- 환경 변수: `SECOND_OPINION_BASE_URL`, `SECOND_OPINION_API_KEY`(선택), `SECOND_OPINION_MODEL`(선택, 기본 `jev-latest`).

## 문서

- `docs/manual.md`: 설치부터 MCP 클라이언트 연결까지 따라 하기
- `docs/close-pipeline.md`: 흐름도, 단계별 입력·출력, 틀림 종류 5가지
- `docs/ai-workflow.md`: 만드는 에이전트와 검사 에이전트를 나눈 방식, 지시문 견본
- `docs/mcp-client-config.example.json`: MCP 클라이언트 설정 견본
- `apps-script/`: 휴대폰 정비 기록 폼 예제. 배포해 시험하지 않았다. 순수 함수만 `node --test`로 시험했다(8개 통과).

## 만든 방식

AI 에이전트가 코드를 썼다. 사람이 설계, 지시, 검증을 맡았다. 만드는 에이전트와 검사 에이전트를 나눴고, 검사 에이전트는 원자료를 직접 읽어 확인했다. 방식은 `docs/ai-workflow.md`에 있다.

넣지 않은 것: 시각화 도구(Tableau)와 오피스 연동 API(Microsoft Graph) 사례는 이 저장소에 없다. 막대 그림 하나(`docs/media/recurrence.svg`)는 표준 라이브러리만으로 그렸다.
