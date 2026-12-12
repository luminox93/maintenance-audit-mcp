# 운영 기록 감사 MCP: 정비 기록과 상품 정보 검수

- 가짜 자료 두 분야(정비 기록, 상품 정보 검수)를 SQLite에 넣고, 한 MCP 서버의 읽기 전용 도구 12개로 질문에 답한다.
- 사람이 쓴 문구 초안(정비 기록 12건, 상품 정보 검수 14건)을 판정 → 독립 검사 → 실행 → 사후 검사로 걸러, 틀린 문구 5건과 틀린 판정 6건의 실행을 막는다. 사후 검사의 틀린 실행은 두 분야 모두 0건이다.
- 닫는 문구를 판정기 여섯 가지로 평가용 1,400건(가짜 자료)에서 쟀다. 혼자 충분한 판정기는 없었다. 규칙과 모델을 함께 쓰고 갈린 건만 사람이 보면 놓친 틀림은 643건 중 5건, 사람 검토는 503건이다(사람이 늘 정답을 안다고 둔 계산).
- 브라우저 데모 페이지에서 닫는 문구를 고치면 같은 Python 검사 함수가 곧바로 다시 판정한다. 질문, 장부 값, 파이프라인, SQL, 평가 경계값도 값을 바꿔 직접 돌린다. `pytest` 165개와 헤드리스 크롬 끝에서 끝 확인 217개가 통과한다.

모든 자료는 가짜 자료다. 두 분야 자료는 seed 값 `20250101`, 평가 묶음은 seed 값 `20250401`로 만든다. 실제 현장 자료가 아니다. 같은 seed 값이면 매번 같은 결과가 나온다.

## 데모 페이지

**[데모 페이지 열기](https://luminox93.github.io/maintenance-audit-mcp/)** (저장소의 `docs/index.html`과 같은 파일, 약 510 KB)

- 첫 화면은 '문구 검사' 탭이다. 왼쪽에 티켓 원자료, 오른쪽에 고칠 수 있는 닫는 문구가 있다. 글자를 고치면 입력이 멈춘 뒤 곧 검사 결과(통과·걸림, 걸린 칸, 까닭)가 바뀐다. "날짜 하루 밀기" 같은 바꿔 보기 단추와 "되돌리기"가 있다.
- 다른 탭: 질문하기(도구 12개, 인자 바꿔 다시 돌리기), 장부 값 바꾸기(사본의 시트 칸을 고친 뒤 어긋남 찾기, 불변 표를 고치려 하면 트리거 오류), 파이프라인(검사 넣고 실행 대 검사 없이 실행, 건별 까닭), SQL(읽기 전용, 한 문장 2.5초 시간 한도), 평가(모델 경계값 슬라이더), 더 보기(휴대폰 기록 폼, 두 번째 판정기, 내 컴퓨터에서 돌리기).
- 위쪽 분야 고르기(정비 기록 / 상품 정보 검수)를 바꾸면 앞의 다섯 탭이 그 분야의 같은 Python 코드로 돈다.
- 페이지를 열면 브라우저 안 Python(Pyodide, 판 번호 고정)을 저절로 받는다. 받는 동안에는 만들기 스크립트가 같은 Python 함수로 미리 돌린 저장된 결과를 먼저 보인다. 작성 환경에서 실행 준비까지 0.7~2.5초 걸렸다(직접 잰 값, 인터넷 속도에 따라 다름).
- 판정 규칙을 JS로 옮기지 않았다. 평가 탭의 경계값별 값만 만들기 스크립트가 결과 파일의 건별 모델 값으로 미리 셌다.
- MCP 프로토콜(stdio 서버)은 브라우저에서 띄우지 않는다. 서버가 등록하는 도구 함수를 직접 부른다. 프로토콜까지는 `scripts/demo_client.py`로 확인한다.
- 실행에 쓰는 바깥 자원은 판 번호를 고정한 Pyodide 주소 하나다(압축 기준 약 6 MB). 받지 못하면 저장된 결과만 남고, 화면에 그 사실을 밝힌다.

## 화면 녹화

![데모 페이지 조작 녹화: 첫 화면에서 닫는 문구의 날짜를 고쳐 걸림, 바꿔 보기와 되돌리기, 질문 인자 바꾸기, 장부 칸 고쳐 어긋남 찾기와 불변 표 오류, 파이프라인 검사 넣음과 없음, 평가 경계값 움직이기, 상품 정보 검수로 바꿔 문구 검사](docs/media/demo.gif)

`scripts/record_demo.py`가 헤드리스 크롬으로 실제 페이지를 조작하며 낱장을 찍고 `ffmpeg`로 이어 붙였다.

## 분야 둘

두 분야는 같은 틀(불변 기록 + 정정 행, 시트 어긋남, 반복 찾기, 대기 날 수, 문구 초안 판정·검사)로 짜여 있다. 두 분야 모두 실제로 도는 코드다.

| 정비 기록 | 상품 정보 검수 |
|---|---|
| 장비 10대, 정비 요청 40건, 정비 기록 60건 | 품목군 5개, 공급사 8곳, 상품 40개, 검수 요청 52건 |
| 정비 시트 ↔ 정비 요청 어긋남 4종 × 2곳 | 운영 시트 ↔ 검수 요청 어긋남 4종 × 2곳 |
| 같은 장비·같은 증상 재발(정비 뒤 10일 안) | 같은 공급사·같은 반려 사유 반복(3건 이상, 정정 반영) |
| 부품 신청 대기 날 수 | 보완 서류 대기 날 수 |
| 닫는 문구 초안 12건: 장비 \| 증상 \| 조치 \| 부품 \| 정비 날짜 | 판정 문구 초안 14건: 상품 \| 품목군 \| 승인·반려 \| 반려 사유 \| 서류 번호 |
| 도구 6개: `robot_history` 외 | 도구 6개: `listing_product_history` 외 |

상품 정보 검수의 품목군별 검수 규칙표(필수 서류, 필수 표시 칸, 금지 표현)는 예제 규칙이며 실제 규제가 아니다. 설명은 `docs/close-pipeline.md`(정비 기록)와 `docs/listing-pipeline.md`(상품 정보 검수)에 있다.

## 요건 ↔ 저장소 위치

| 낱말 | 저장소 안 증거 | 확인 방법 |
|---|---|---|
| SQL | `sql/schema.sql`·`sql/listing/schema.sql`(표·보기·불변 트리거), 질의 10개(`sql/queries/`, `sql/listing/queries/`) | 데모 페이지 SQL 탭, `pytest tests/test_queries.py tests/listing/test_listing_queries.py` |
| Python | `data/generate.py`, `src/maintenance_audit/`, `tests/` | `pytest` |
| MCP | `src/maintenance_audit/server.py`가 도구 12개 등록 | `python scripts/demo_client.py` |
| 검수 자동화 | `src/maintenance_audit/pipeline/`, `src/maintenance_audit/listing/pipeline/` | 아래 전후 비교 표 |
| AI 판정 보조 | `pipeline/second_opinion.py`, `scripts/run_second_opinion.py` | 아래 두 번째 판정기 결과, `docs/second-opinion.md` |
| 오류 패턴 분석 | 도구 `recurrence_check`·`listing_repeat_rejections`, `docs/media/*.svg` | `python scripts/plot_recurrence.py` |
| 휴대폰 입력 | `apps-script/` | 아래 기록 폼 |
| 엑셀 | `src/maintenance_audit/export/`, `scripts/export_to_excel_graph.py` | 아래 내보내기의 실제 실행 출력과 보기 전용 링크 |
| 문서 전달·교육 | `docs/manual.md`, `docs/ai-workflow.md` | 문서대로 따라 하기 |

## 실행 방법

```bash
pip install -e ".[dev]"
python data/generate.py
python -m maintenance_audit.listing.generate
pytest
```

파이썬 3.11 이상이 필요하다. 처음이라면 `docs/manual.md`를 따른다.

- `pytest`: 시험 165개 통과. 헤드리스 크롬이 필요한 데모 페이지 확인 1개는 기본 실행에서 빠지고 `pytest -m browser`로 따로 돈다.
- `python scripts/demo_client.py`: 실제 MCP 클라이언트로 stdio 서버를 띄워 도구 12개를 부른다.
- `python scripts/check_demo_page.py`: 헤드리스 크롬으로 데모 페이지의 두 분야 여섯 탭에서 값을 바꿔 보고, 결과를 같은 입력의 Python 직접 실행·고정 파일과 견준다. 첫 화면(1440×900, 360×800)에 입력 칸이 보이는지도 본다(통과 217, 실패 0).

`scripts/demo_client.py` 출력 일부:

```text
도구 12개: robot_history, part_location, open_issues, recurrence_check, find_mismatch, waiting_parts, listing_product_history, listing_document_status, listing_pending_reviews, listing_repeat_rejections, listing_sheet_mismatch, listing_supplement_waiting

[l4] listing_repeat_rejections({'min_count': 3}) → 1행
vendor_id            | reason_code          | reject_count         | first_rejected_at    | last_rejected_at
---------------------+----------------------+----------------------+----------------------+---------------------
V-05                 | banned_phrase        | 3                    | 2025-01-12T09:17:00  | 2025-01-17T12:22:00
```

## 판정·검사 파이프라인 전후 비교

같은 원자료 복사본에서, 독립 검사 없이 판정 건을 모두 실행한 경우와 견줬다. 모든 수는 `python -m maintenance_audit.pipeline.run`과 `python -m maintenance_audit.listing.pipeline.run`의 출력이다.

| 분야 | 방식 | 실행한 건수 | 틀린 실행 건수 |
|---|---|---|---|
| 정비 기록 (판정 닫음 10건) | 검사 없이 실행 | 10 | 5 |
| 정비 기록 | 독립 검사 뒤 실행 | 5 | 0 |
| 상품 정보 검수 (판정 승인 9·반려 3건) | 검사 없이 실행 | 12 | 6 |
| 상품 정보 검수 | 독립 검사 뒤 실행 | 6 | 0 |

일반 규칙: 판정은 문구를 보지 않는다. 독립 검사는 판정에서 요청 번호만 받고, 문구와 맞는 값은 원자료에서 새 읽기 전용 연결로 다시 읽는다. 실행 여부는 이 결정적 규칙이 정한다.

## 두 번째 판정기: 로컬 모델 실제 실행 결과

오픈소스 판정 모델 서버 `laya` 0.6.0(응답 모델 이름 `laya-rl-agent`)을 이 컴퓨터에 띄워, 정비 기록 닫는 문구 초안 12건을 건마다 3번씩 실제로 물었다. 값이 흔들린 건은 0건이다. 결과 파일은 `data/fixtures/second_opinion_results.json`이다.

작은 로컬 모델은 기본 질문에서 규칙 검사가 잡은 틀린 문구 5건 중 5건을 놓쳤다(12건 모두 "맞음"이라고 답함). 그래서 실행 여부는 규칙 검사가 정하고, 모델 값은 규칙 검사와 갈릴 때 사람 확인 표시(`needs_human`)를 붙이는 데만 쓴다.

기본 질문(`baseline`) 건별 결과. 모델 값은 noul(0.5 이상 = 맞음)이다.

| 정비 요청 번호 | 판정 | 규칙 검사 | 모델 값 | 모델 답 | 갈림 |
|---|---|---|---|---|---|
| T-0023 | `hold` | 맞음 | 0.9887 | 맞음 | 같음 |
| T-0024 | `close` | 틀림(`wrong_date`) | 0.9408 | 맞음 | 갈림 |
| T-0025 | `close` | 틀림(`wrong_action`) | 0.9559 | 맞음 | 갈림 |
| T-0028 | `close` | 맞음 | 0.9939 | 맞음 | 같음 |
| T-0029 | `close` | 맞음 | 0.9823 | 맞음 | 같음 |
| T-0030 | `close` | 틀림(`wrong_equipment`) | 0.8186 | 맞음 | 갈림 |
| T-0031 | `close` | 틀림(`wrong_symptom`) | 0.9858 | 맞음 | 갈림 |
| T-0033 | `hold` | 맞음 | 0.9931 | 맞음 | 같음 |
| T-0034 | `close` | 맞음 | 0.9915 | 맞음 | 같음 |
| T-0035 | `close` | 맞음 | 0.9950 | 맞음 | 같음 |
| T-0037 | `close` | 틀림(`wrong_part`) | 0.8606 | 맞음 | 갈림 |
| T-0039 | `close` | 맞음 | 0.9845 | 맞음 | 같음 |

질문을 바꿔 본 시도:

| 시도 | 바꾼 것 | 규칙과 같음 | 갈림 | 틀린 문구를 놓침 | 맞는 문구를 틀림으로 |
|---|---|---|---|---|---|
| `baseline` | 파이프라인 기본 질문 | 7 | 5 | 5 | 0 |
| `field_pairs` | 칸마다 짝을 지은 state | 7 | 5 | 5 | 0 |
| `criteria` | 기본 state에 criteria(true·false 뜻)를 더함 | 7 | 5 | 5 | 0 |
| `two_lines` | state를 두 줄 글로 바꿈 | 9 | 3 | 3 | 0 |
| `inverted` | 거꾸로 물음(예 = 어긋남) | 5 | 7 | 0 | 7 |

`two_lines`를 기본 질문으로 바꾸지 않았다. 12건에 맞춰 고른 질문이라 다른 자료에서 나을 근거가 없다. 설치·띄우기·돌리는 차례는 `docs/second-opinion.md`에 있다. 같은 질문을 유료 Jev(OpenRouter)로 돌려 견준 결과는 그 문서 6절과 `data/fixtures/second_opinion_results_jev.json`에 있다. 켜는 법: 환경 변수 `SECOND_OPINION_BASE_URL`에 서버 주소를 넣는다.

## 대량 가짜 자료 평가

12건으로는 적어서, 자주 생기는 틀림 꼴을 추상화한 틀림 종류 12가지를 따라 닫는 문구 2,000건(맞음 1,000, 틀림 12종 900, 애매 100)을 정답과 함께 만들고 평가용 1,400건으로 판정기 여섯 가지를 쟀다. 정규화 규칙 검사는 잘못 잡은 것이 0건이지만 다른 자료의 자유 문장에만 있는 틀림 237건을 "맞음"으로 통과시켰다. 유료 Jev(`two_lines` 질문)는 틀린 문구 95.2%를 잡았지만 맞는 문구 38.9%도 틀렸다고 했다. 둘이 갈린 건만 사람에게 보내면 놓친 틀림은 643건 중 5건, 사람 검토는 503건이다(사람이 늘 정답을 안다고 둔 계산). 로컬 Laya는 값이 정답을 거의 가르지 못했다. 가짜 자료라 실제 정확도가 아니다. 표·그림·한계·다시 돌리기는 [docs/evaluation.md](docs/evaluation.md)에 있다.

## 휴대폰 기록 폼 (Apps Script)

휴대폰 기록 폼은 실제 구글 Apps Script 웹 앱으로 배포해 시험했다. [폼 열기](https://script.google.com/macros/s/AKfycbx17uKeWQpv5cXE3XMu-gQOOyE9j2nZi6fxAuN-b5HHlqjQCgpMewYnTci21-mdzrQr/exec)에서 한 줄을 보내면 [기록 시트(보기 전용)](https://docs.google.com/spreadsheets/d/1huj5yk9sZvJnyfIDpZOElpm0QVTmQuIIMi3KG2hd25k/edit)의 "기록" 탭에 한 줄이 더해진다. 공개 폼이라 시트 500줄, 하루 200건, 같은 내용 연속 제출을 막는다.

- 글은 칸마다 500자까지다. `=`·`+`·`-`·`@`로 시작하는 글은 수식이 아니라 글자로 저장한다.
- 코드와 배포 차례, 배포 시험 결과 표는 `apps-script/README.md`에 있다. 순수 함수 시험: `node --test apps-script/logic.test.js`(11개 통과).

## 내보내기: 엑셀(Microsoft Graph)·Tableau

- `scripts/export_to_excel_graph.py`: Microsoft Graph API로 OneDrive에 엑셀 통합 문서를 쓰고, 다시 읽어 행 수·칸 값을 대조한 뒤 보기 전용 링크를 만든다. 로그인은 기기 코드 흐름이다(화면에 뜬 주소에서 코드를 넣고 로그인). 개인 Microsoft 계정과 그 계정의 앱 등록으로 실제로 돌렸다.

  ```bash
  GRAPH_CLIENT_ID=<앱 등록의 클라이언트 ID> python scripts/export_to_excel_graph.py
  ```

  실제 실행 출력:

  ```text
  방식: workbook
  시트 pipeline: 쓴 행 12, 읽은 행 12, 맞음
  시트 mismatch: 쓴 행 9, 읽은 행 9, 맞음
  ```

  결과 통합 문서: [보기 전용 링크](https://1drv.ms/x/c/6cb95ef383eaa1eb/IQBAS5QIDldIQIceG8VeQXGZAWAtvDZr4vddWPRviyecSno)(로그인 없이 열림).

  공식 문서는 개인 OneDrive에서 통합 문서 API가 안 된다고 적지만 이번 실행에서는 통했다(방식 `workbook`, 칸 쓰기 API). 그래서 스크립트는 먼저 통합 문서 API를 해 보고, 막히면 다 채운 `.xlsx`를 올리고 다시 내려받아 대조하는 방식(`file`)으로 내려간다.

- `scripts/export_tableau_data.py`: Tableau Public용 데이터 내보내기 스크립트다. 긴 꼴 CSV 네 개(재발, 어긋남, 파이프라인 단계, 닫는 문구 틀림)를 `build/tableau/`에 만든다. 시트 네 개와 대시보드 하나를 만드는 차례는 `docs/tableau-dashboard.md`에 있다.

  ```bash
  python scripts/export_tableau_data.py
  ```

- 요청 꼴·응답 처리와 막혔을 때 내려가는 길은 전송을 갈아 끼운 시험으로 확인한다(`tests/test_export_graph.py`, `tests/test_export_tables.py`).

## 문서

- `docs/manual.md`: 설치부터 MCP 클라이언트 연결까지 따라 하기
- `docs/close-pipeline.md`: 정비 기록 닫는 문구 파이프라인(흐름도, 단계별 입력·출력, 틀림 종류 5가지)
- `docs/listing-pipeline.md`: 상품 정보 검수 판정 파이프라인(규칙표, 틀린 판정 6가지)
- `docs/second-opinion.md`: 두 번째 판정기 설치·실행 기록
- `docs/tableau-dashboard.md`: Tableau Public 대시보드 만드는 차례(데이터 내보내기 스크립트 다음 단계)
- `docs/ai-workflow.md`: 만드는 에이전트와 검사 에이전트를 나눈 방식, 지시문 견본
- `docs/mcp-client-config.example.json`: MCP 클라이언트 설정 견본

## 만든 방식

AI 에이전트가 코드를 썼다. 사람이 설계, 지시, 검증을 맡았다. 만드는 에이전트와 검사 에이전트를 나눴고, 검사 에이전트는 원자료를 직접 읽어 확인했다. 방식은 `docs/ai-workflow.md`에 있다.
