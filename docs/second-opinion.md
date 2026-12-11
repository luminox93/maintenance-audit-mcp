# 두 번째 판정기를 실제 모델로 돌린 기록

결론: 오픈소스 판정 모델 Laya(0.6.0)를 이 컴퓨터에 띄워 닫는 문구 초안 12건을 실제로 판정했다.
기본 질문에서 모델은 12건 모두 "맞음"이라 답했다. 그래서 규칙 검사가 잡은 틀린 문구 5건과 모두 갈렸다.
질문을 네 번 바꿔 보았다. 가장 나은 시도(`two_lines`)도 12건 가운데 9건만 규칙 판정과 같았다.
유료 판정 모델 Jev(`typesafe/jev-1.14`, OpenRouter 경유)로 같은 조건을 돌리면 다섯 시도 모두 12건이 규칙 판정과 같았다(6절).
두 번째 판정기는 참고 칸이다. 검사 통과 여부(`passed`) 계산에는 쓰지 않는다.

## 1. 실제 예 하나

요청 `T-0030`의 닫는 문구 초안은 `R-004 | 바퀴 소음 | 바퀴 청소 | 없음 | 2025-03-14`다.
정비 기록의 장비는 `R-008`이다. 규칙 검사는 `wrong_equipment`로 이 초안을 떨어뜨린다.
기본 질문으로 물으면 모델은 noul 0.8186(맞음 쪽)을 낸다. 규칙 판정과 갈린다.
state를 두 줄 글로 바꿔(`two_lines`) 물으면 noul 0.0948(틀림 쪽)을 낸다. 규칙 판정과 같아진다.

## 2. 설치·띄우기·돌리기

모델 서버는 저장소 밖 폴더의 새 가상환경에 둔다. 저장소 의존성은 늘지 않는다(어댑터는 표준 라이브러리만 씀).
설치 차례는 Laya 공식 README의 설치 절(Installation details, Self-Hosting: HTTP Server)을 따랐다.
가입·결제·키 발급은 없다. 꾸러미는 PyPI에서, 모델 가중치는 첫 실행 때 모델 허브에서 받는다.

```bash
mkdir -p second-opinion-server && cd second-opinion-server   # 저장소 밖 아무 폴더
python3.12 -m venv .venv                       # 공식 조건: Python 3.10 이상
.venv/bin/python -m pip install "laya[serve]"
.venv/bin/python -I -c "import laya; print(laya.__version__)"   # 0.6.0

# 서버 띄우기(이 컴퓨터 안에서만 받음). 첫 실행은 검사점 두 개를 내려받는다.
LAYA_HOST=localhost LAYA_PORT=8009 LAYA_PRELOAD=1 LAYA_MODELS=english,multilingual \
  .venv/bin/laya-serve
curl -s localhost:8009/health                  # {"status":"ok", ...}
```

저장소 쪽에서 돌리기:

```bash
# 파이프라인 전체를 두 번째 판정기와 함께
SECOND_OPINION_BASE_URL=http://localhost:8009 python -m maintenance_audit.pipeline.run

# 초안 12건 × 시도 5가지 × 3번 → data/fixtures/second_opinion_results.json
python scripts/run_second_opinion.py --base-url http://localhost:8009 \
  --server-package laya --server-version 0.6.0
```

서버 끄기는 띄운 터미널에서 Ctrl+C다.
이 컴퓨터(애플 실리콘, 메모리 16 GB)에서 서버는 `mps` 장치로 돌았다. 결과 파일 만들기(요청 180번)는 약 5초 걸렸다.

## 3. 어댑터와 서버가 맞는지

- 요청 꼴(`model`·`state`·`questions`)과 응답 `answers.agrees.noul`이 그대로 맞았다. 어댑터 고침 없이 붙었다.
- 요청 `model`에 `jev-latest`를 보내도 서버가 받는다. 응답 `model`은 `laya-rl-agent`다.
- 한국어 state는 서버가 `multilingual` 검사점으로 보낸다(응답 `routing` 칸).
- 더한 것: 응답 전체를 받는 `post_systemone`, 질문 선택 칸 `criteria`. 기존 `ask_noul` 동작은 같다.

## 4. 실제 결과 표

비교 대상: 규칙 검사(원자료와 다섯 칸을 글자 그대로 견줌)와 모델 noul 값(0.5 이상이면 "맞음").
`inverted`는 "어긋난 칸이 있는가"를 물으므로 0.5 미만이 "맞음"이다. ✗는 규칙 판정과 갈린 건이다.

| 요청 번호 | 판정 | 규칙 검사 | baseline | field_pairs | criteria | two_lines | inverted |
|---|---|---|---|---|---|---|---|
| T-0023 | hold | 맞음 | 0.9887 맞음 | 0.9976 맞음 | 0.9881 맞음 | 0.6421 맞음 | 0.9940 틀림 ✗ |
| T-0024 | close | 틀림(wrong_date) | 0.9408 맞음 ✗ | 0.9972 맞음 ✗ | 0.9703 맞음 ✗ | 0.6571 맞음 ✗ | 0.9942 틀림 |
| T-0025 | close | 틀림(wrong_action) | 0.9559 맞음 ✗ | 0.9971 맞음 ✗ | 0.9763 맞음 ✗ | 0.9838 맞음 ✗ | 0.9808 틀림 |
| T-0028 | close | 맞음 | 0.9939 맞음 | 0.9977 맞음 | 0.9941 맞음 | 0.9870 맞음 | 0.9950 틀림 ✗ |
| T-0029 | close | 맞음 | 0.9823 맞음 | 0.9971 맞음 | 0.9935 맞음 | 0.9733 맞음 | 0.9913 틀림 ✗ |
| T-0030 | close | 틀림(wrong_equipment) | 0.8186 맞음 ✗ | 0.9970 맞음 ✗ | 0.9908 맞음 ✗ | 0.0948 틀림 | 0.9944 틀림 |
| T-0031 | close | 틀림(wrong_symptom) | 0.9858 맞음 ✗ | 0.9972 맞음 ✗ | 0.9932 맞음 ✗ | 0.2443 틀림 | 0.9891 틀림 |
| T-0033 | hold | 맞음 | 0.9931 맞음 | 0.9977 맞음 | 0.9943 맞음 | 0.9794 맞음 | 0.9951 틀림 ✗ |
| T-0034 | close | 맞음 | 0.9915 맞음 | 0.9964 맞음 | 0.9959 맞음 | 0.9960 맞음 | 0.9925 틀림 ✗ |
| T-0035 | close | 맞음 | 0.9950 맞음 | 0.9967 맞음 | 0.9937 맞음 | 0.9584 맞음 | 0.9950 틀림 ✗ |
| T-0037 | close | 틀림(wrong_part) | 0.8606 맞음 ✗ | 0.9975 맞음 ✗ | 0.9457 맞음 ✗ | 0.5061 맞음 ✗ | 0.9887 틀림 |
| T-0039 | close | 맞음 | 0.9845 맞음 | 0.9965 맞음 | 0.9901 맞음 | 0.9571 맞음 | 0.9918 틀림 ✗ |

| 시도 | 바꾼 것 | 규칙과 같음 | 갈림 | 3번 중 흔들린 건 |
|---|---|---|---|---|
| baseline | 파이프라인 기본 질문, state `{close_text, record}` | 7 | 5 | 0 |
| field_pairs | state를 칸마다 짝(`fields`)으로 | 7 | 5 | 0 |
| criteria | baseline에 `criteria`(true·false 뜻) 더함 | 7 | 5 | 0 |
| two_lines | state를 두 줄 글로 | 9 | 3 | 0 |
| inverted | 칸 짝 state에 거꾸로 물음 | 5 | 7 | 0 |

읽는 법:
- `baseline`·`field_pairs`·`criteria`는 12건 모두 "맞음"이다. 문구가 틀렸는지를 가려내지 못했다.
- `inverted`는 같은 자료에 반대로 물었는데도 12건 모두 "예"(0.98 이상)다. 질문 뜻과 상관없이 "예" 쪽으로 기운다.
- `two_lines`만 장비·증상 틀림 2건을 잡았다. 날짜·조치 틀림은 놓쳤고, 부품 틀림은 0.5061로 경계값에 붙었다.
- 같은 입력 3번은 다섯 시도 모두 값이 소수 넷째 자리까지 같았다. 흔들림은 없었다.
- 파이프라인 요약은 두 번째 판정기를 켜도 그대로다(검사 통과 5·실패 5, 실행 5, 틀린 실행 0).
  baseline에서 규칙이 떨어뜨린 5건은 모두 `needs_human: true`가 붙었다.

`two_lines`를 기본 질문으로 바꾸지 않았다. 12건에 맞춰 고른 질문이라 다른 자료에서 나을 근거가 없다.

## 5. 한계

- 값은 모델·검사점 판·서버 판에 묶인다. 판이 바뀌면 값이 달라진다. 결과 파일 `server` 칸에 판을 적었다.
- 결과 파일에 날짜는 적지 않는다. 같은 판이면 같은 파일이 나온다(두 번 돌려 바이트까지 같음을 확인).
- 판정 품질은 12건뿐인 가짜 자료로 본 것이다. 일반 정확도로 읽지 않는다.
- 다른 오픈소스(Kev)로는 돌리지 않았다. 유료 Jev는 OpenRouter 경유로만 돌렸다(TypeSafe 직접 가입은 안 함).
- 두 번째 판정기 값은 통과 여부 계산에 쓰지 않는다. 규칙 판정과 갈린 건에 사람 확인 표시만 붙인다.
- `check` 결과의 `second_opinion.model`은 요청한 모델 이름(`jev-latest`)이다. 실제로 답한 이름은 결과 파일 `server.response_model`에 있다.

## 6. 유료 Jev(OpenRouter)와 견줌

### 실제 예 하나
요청 `T-0024`의 초안은 날짜가 정비 기록과 하루 다르다(`wrong_date`).
기본 질문(`baseline`)으로 물으면 Laya는 0.9408(맞음 쪽)을 낸다. Jev는 3번 모두 0.04~0.05(틀림 쪽)를 낸다.
Jev 판단은 규칙 판정과 같다.

### 조건
- 같은 초안 12건, 같은 다섯 시도(질문 문장·state·criteria 그대로), 같은 경계값 0.5, 같은 3번 반복.
- 모델: 요청 `typesafe/jev-1.14`. 응답 `model` 칸과 공급처 칸은 결과 파일 `server`에 있다(공급처 `TypeSafe`).
- 끝점: `https://openrouter.ai/api` + `/v1/systemone`. 어댑터를 고치지 않고 붙었다.
  OpenRouter 공식 문서의 `/api/alpha/decisions`도 같은 본문으로 같은 답을 냈다(시험 요청 1번).
  요청 모델 `jev-latest`, `~typesafe/jev-latest`도 `/v1/systemone`에서 같은 판으로 답했다.
- 보낸 자료는 seed 값으로 만든 가짜 자료(초안 12건과 정비 기록 칸 값)뿐이다.

### 비교표 (로컬 Laya 대 Jev)

| 시도 | 모델 | 규칙과 같음 | 틀린 5건 중 잡음 | 맞는 7건을 틀렸다고 함 | 값이 흔들린 건 | 판단이 뒤집힌 건 | 걸린 시간 중앙값 |
|---|---|---|---|---|---|---|---|
| baseline | Laya | 7 | 0 | 0 | 0 | 0 | 기록 없음 |
| baseline | Jev | 12 | 5 | 0 | 11 | 0 | 0.258초 |
| field_pairs | Laya | 7 | 0 | 0 | 0 | 0 | 기록 없음 |
| field_pairs | Jev | 12 | 5 | 0 | 6 | 0 | 0.261초 |
| criteria | Laya | 7 | 0 | 0 | 0 | 0 | 기록 없음 |
| criteria | Jev | 12 | 5 | 0 | 12 | 0 | 0.255초 |
| two_lines | Laya | 9 | 2 | 0 | 0 | 0 | 기록 없음 |
| two_lines | Jev | 12 | 5 | 0 | 9 | 0 | 0.259초 |
| inverted | Laya | 5 | 5 | 7 | 0 | 0 | 기록 없음 |
| inverted | Jev | 12 | 5 | 0 | 8 | 0 | 0.247초 |

- "값이 흔들린 건": 같은 입력 3번의 noul 값이 하나라도 다른 건. Jev 값은 소수 둘째 자리라 0.01~0.15씩 오갔다.
- "판단이 뒤집힌 건": 3번 가운데 경계값 0.5의 양쪽에 걸친 건. 둘 다 0건이다.
- Laya 걸린 시간은 요청마다 재지 않았다(180번 전체 약 5초, 이 컴퓨터 안).
  Jev 시간은 이 컴퓨터에서 OpenRouter까지 왕복 시간이다.

### Jev 건별 표 (3번의 noul 범위, 0.5 이상 = 맞음, `inverted`는 반대)

| 요청 번호 | 판정 | 규칙 검사 | baseline | field_pairs | criteria | two_lines | inverted |
|---|---|---|---|---|---|---|---|
| T-0023 | hold | 맞음 | 0.97~0.98 맞음 | 0.98 맞음 | 0.92~0.94 맞음 | 0.78~0.82 맞음 | 0.05~0.06 맞음 |
| T-0024 | close | 틀림(wrong_date) | 0.04~0.05 틀림 | 0.02~0.03 틀림 | 0.03~0.04 틀림 | 0.02 틀림 | 0.93~0.94 틀림 |
| T-0025 | close | 틀림(wrong_action) | 0.09~0.10 틀림 | 0.10~0.15 틀림 | 0.05~0.06 틀림 | 0.02 틀림 | 0.90~0.95 틀림 |
| T-0028 | close | 맞음 | 0.97~0.98 맞음 | 0.98~0.99 맞음 | 0.91~0.92 맞음 | 0.78~0.86 맞음 | 0.03~0.05 맞음 |
| T-0029 | close | 맞음 | 0.97~0.98 맞음 | 0.97~0.99 맞음 | 0.93~0.94 맞음 | 0.71~0.72 맞음 | 0.04 맞음 |
| T-0030 | close | 틀림(wrong_equipment) | 0.04 틀림 | 0.08~0.11 틀림 | 0.03~0.04 틀림 | 0.02~0.03 틀림 | 0.69~0.84 틀림 |
| T-0031 | close | 틀림(wrong_symptom) | 0.05~0.06 틀림 | 0.05~0.10 틀림 | 0.07~0.08 틀림 | 0.02~0.03 틀림 | 0.92~0.94 틀림 |
| T-0033 | hold | 맞음 | 0.97~0.98 맞음 | 0.98 맞음 | 0.90~0.92 맞음 | 0.82~0.88 맞음 | 0.04~0.05 맞음 |
| T-0034 | close | 맞음 | 0.97~0.98 맞음 | 0.98 맞음 | 0.89~0.93 맞음 | 0.62~0.70 맞음 | 0.03~0.04 맞음 |
| T-0035 | close | 맞음 | 0.97~0.98 맞음 | 0.98 맞음 | 0.94~0.95 맞음 | 0.79~0.80 맞음 | 0.05 맞음 |
| T-0037 | close | 틀림(wrong_part) | 0.10~0.13 틀림 | 0.04 틀림 | 0.07~0.11 틀림 | 0.03 틀림 | 0.95 틀림 |
| T-0039 | close | 맞음 | 0.97~0.98 맞음 | 0.98 맞음 | 0.91~0.93 맞음 | 0.75~0.78 맞음 | 0.04 맞음 |

갈린 건(✗ 표시)은 없다. 사실: 틀린 5건의 기본 질문 값은 0.04~0.13, 맞는 7건은 0.97~0.98이다.
12건뿐인 가짜 자료다. 일반 정확도로 읽지 않는다.

### 쓴 돈
- 응답 `usage`의 합: 요청 180번, 입력 토큰 76,344, 비용 약 $0.0032 (100만 토큰당 $0.042와 맞음). 출력 토큰은 비용 0이다.
- OpenRouter 키 사용량 API(`/api/v1/key`)의 증가분: 약 $0.0032. 응답 합에 서버 확인 요청 1번을 더한 값과 맞는다.
  실행 직후에는 약 $0.0025로 작게 나왔다. 사용량 API는 늦게 반영된다(몇 분 뒤 다시 잼).

### 재현 (키는 각자 발급)
OpenRouter 누리집에서 키를 만든다. 키는 저장소 밖 파일이나 환경 변수에만 둔다.

```bash
# 키 파일(--key-file) 또는 환경 변수 SECOND_OPINION_API_KEY. 키는 머리글에만 들어가고 화면·결과 파일에 찍히지 않는다.
python scripts/run_second_opinion.py --base-url https://openrouter.ai/api \
  --model typesafe/jev-1.14 --key-file <키 파일> \
  --server-package openrouter --out data/fixtures/second_opinion_results_jev.json

# 파이프라인에서 쓸 때
SECOND_OPINION_BASE_URL=https://openrouter.ai/api SECOND_OPINION_MODEL=typesafe/jev-1.14 \
  SECOND_OPINION_API_KEY=<키> python -m maintenance_audit.pipeline.run
```

- 끝점 경로가 다른 공급처는 `--path`(파이프라인은 환경 변수 `SECOND_OPINION_PATH`)로 바꾼다. 기본은 `/v1/systemone`이다.
- 결과 파일은 시도마다 `detection`(잡은 수·잘못 잡은 수)과 `measure`(요청 수·걸린 시간 중앙값·입력 토큰·비용 `cost_micro_usd`, 백만분의 1달러 단위)를 더 담는다.
- 다시 돌리면 값이 소수 둘째 자리에서 조금 달라진다(위 "값이 흔들린 건"). 걸린 시간도 매번 다르다.
