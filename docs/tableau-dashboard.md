# Tableau Public 대시보드 설계

파이프라인 결과 CSV 네 개로 시트 네 개와 대시보드 하나를 만든다. 사람이 10분 안에 따라 만들 수 있게 단계를 적는다.

## 1. 데이터 만들기

```bash
.venv/bin/python scripts/export_tableau_data.py
```

`build/tableau/` 아래에 파일 네 개가 생긴다. 모두 긴 꼴이다(한 행 = 한 사건 또는 한 단계). seed 값 자료 기준 행 수다.

| 파일 | 한 행의 뜻 | 칸 | 행 수 |
|---|---|---|---|
| `pipeline_stages.csv` | 파이프라인 한 갈래의 한 단계 | scenario, stage_order, stage, count | 11 |
| `recurrence.csv` | 정비 뒤 10일 안에 같은 증상이 다시 열린 한 쌍 | equipment_id, symptom, first_request_id, next_request_id, first_performed_date, next_opened_date, gap_days | 4 |
| `mismatch.csv` | 정비 시트와 정비 요청이 어긋난 한 곳 | kind, row_no, request_id, sheet_value, request_value | 8 |
| `close_text_failures.csv` | 닫는 문구 검사에서 틀린 한 칸 | request_id, failure_kind | 5 |

`scenario` 값은 둘이다. `with_check`는 독립 검사를 거친 갈래, `without_check`는 검사 없이 판정 close 건을 모두 실행한 갈래다.

## 2. 데이터 올리기

1. Tableau Public에 로그인한다.
2. 위쪽 **Create** → **Web Authoring**을 누른다.
3. 연결 창에 `pipeline_stages.csv`를 끌어 놓는다.
4. 나머지 세 파일은 위 메뉴 **Data** → **New Data Source**로 하나씩 더한다.

참고: 웹 만들기에서 데이터 원본을 여러 개 더하는 메뉴 이름은 판에 따라 다를 수 있다(미확인). 막히면 맥용 Tableau Desktop Public Edition에서 같은 차례로 만든다.

## 3. 시트 설계

칸 이름은 CSV 머리 행 그대로다. "끌어 놓는다"는 왼쪽 데이터 창에서 칸을 해당 선반으로 옮긴다는 뜻이다.

### 시트 1 `파이프라인 단계`

- 목적: 검사가 잘못된 실행을 얼마나 막았는지 한눈에 본다.
- 데이터: `pipeline_stages.csv`

| 선반 | 칸 | 설정 |
|---|---|---|
| 행 | `stage` | 정렬: 필드 `stage_order` 기준 오름차순 |
| 열 | `count` | 합계(SUM) |
| 색 | `scenario` | `with_check` 진한 색, `without_check` 옅은 색 |
| 레이블 | `count` | 막대 끝에 수 표시 |

1. `stage`를 행에 끌어 놓는다.
2. `count`를 열에 끌어 놓는다.
3. `scenario`를 행의 `stage` 앞에 끌어 놓는다(갈래별로 묶인 가로 막대).
4. `scenario`를 마크 카드 **색**에 끌어 놓는다.
5. 행의 `stage` 알약 → **정렬** → 필드 `stage_order`, 합계, 오름차순.
6. `count`를 마크 카드 **레이블**에 끌어 놓는다.

읽는 법: `without_check` 갈래의 `wrong_executions` 막대가 길고 `with_check` 갈래는 0이면 검사가 일을 한 것이다.

### 시트 2 `재발`

- 목적: 정비 뒤 며칠 만에 같은 증상이 다시 생겼는지 본다.
- 데이터: `recurrence.csv`

| 선반 | 칸 | 설정 |
|---|---|---|
| 행 | `equipment_id`, `symptom` | 차원 |
| 열 | `gap_days` | 합계(행마다 한 쌍이라 값 그대로) |
| 색 | `symptom` | |
| 도구 설명 | `first_request_id`, `next_request_id`, `first_performed_date`, `next_opened_date` | |

1. `equipment_id`를 행에, 그 오른쪽에 `symptom`을 끌어 놓는다.
2. `gap_days`를 열에 끌어 놓는다.
3. `symptom`을 **색**에 끌어 놓는다.
4. 요청 번호 두 개와 날짜 두 개를 **도구 설명**에 끌어 놓는다.
5. 열 축에 참조선 하나: 축 오른쪽 클릭 → **Add Reference Line** → 상수 10(재발 판정 창 10일).

### 시트 3 `어긋남`

- 목적: 정비 시트와 정비 요청이 어긋난 종류별 수를 본다.
- 데이터: `mismatch.csv`

| 선반 | 칸 | 설정 |
|---|---|---|
| 행 | `kind` | 차원 |
| 열 | `request_id` | 측정값 → 카운트(CNT) |
| 색 | `kind` | |
| 도구 설명 | `request_id`, `row_no`, `sheet_value`, `request_value` | |

1. `kind`를 행에 끌어 놓는다.
2. `request_id`를 열에 끌어 놓고, 알약 → **Measure** → **Count**로 바꾼다.
3. `kind`를 **색**에 끌어 놓는다.
4. `row_no`, `sheet_value`, `request_value`를 **도구 설명**에 끌어 놓는다.
5. 막대를 큰 것부터: 위쪽 도구 막대의 내림차순 정렬 단추를 누른다.

`row_no`가 빈 행은 시트에 없는 정비 요청(`missing_in_sheet`)이다.

### 시트 4 `닫는 문구 틀림`

- 목적: 판정이 close로 냈지만 검사가 걸러 낸 닫는 문구가 어느 칸에서 틀렸는지 본다.
- 데이터: `close_text_failures.csv`

| 선반 | 칸 | 설정 |
|---|---|---|
| 행 | `failure_kind` | 차원 |
| 열 | `request_id` | 카운트(CNT) |
| 레이블 | `request_id` | 차원으로(어느 요청인지 막대에 표시) |

1. `failure_kind`를 행에 끌어 놓는다.
2. `request_id`를 열에 끌어 놓고 **Count**로 바꾼다.
3. `request_id`를 한 번 더 **레이블**에 끌어 놓고 알약 → **Dimension**으로 바꾼다.

## 4. 대시보드

1. 아래쪽 **New Dashboard** 단추를 누른다.
2. 크기: **Automatic**.
3. 왼쪽 시트 목록에서 끌어 2×2로 놓는다.

| 위치 | 시트 |
|---|---|
| 왼쪽 위 | 파이프라인 단계 |
| 오른쪽 위 | 닫는 문구 틀림 |
| 왼쪽 아래 | 재발 |
| 오른쪽 아래 | 어긋남 |

4. 위쪽에 글 상자 하나: "seed 값 자료로 만든 정비 감사 파이프라인 결과".
5. 범례가 겹치면 범례를 오른쪽 위 시트 아래로 옮기거나 지운다.

## 5. 저장·공개

1. **File** → **Publish As**(또는 **Save**)를 누르고 이름을 넣는다. 예: `maintenance-audit`.
2. 저장하면 프로필에 공개된다. Tableau Public에 저장한 것은 주소를 아는 누구나 볼 수 있다.
3. 공개 주소 꼴(미확인, 저장 뒤 브라우저 주소 창에서 확인): `https://public.tableau.com/app/profile/<프로필 이름>/viz/<통합 문서 이름>/<시트 이름>`

## 근거

- Tableau Public은 무료다. 웹 만들기(in-platform Web Authoring)와 Tableau Desktop Public Edition 둘 다로 만들 수 있다. Desktop Public Edition은 맥을 지원한다. 통합 문서당 1,500만 행 한도. 자료 원본은 추출만 되고, CSV는 자동 새로 고침이 안 된다. — https://help.tableau.com/current/pro/desktop/en-us/public_faq.htm
- 웹 만들기는 CSV 같은 글 자료 원본을 올릴 수 있다. **Create** → **Web Authoring** 차례와 **File** → **Publish As** 메뉴 이름은 Tableau 블로그(2021)와 Trailhead 교육 단원에서 옮겼다. 지금 화면과 다를 수 있다. — https://www.tableau.com/blog/now-beta-save-time-web-authoring-tableau-public , https://trailhead.salesforce.com/content/learn/modules/data-storytelling-tableau-public/connect-to-data-and-publish-a-viz
