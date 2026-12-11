# 두 번째 판정기를 실제 모델로 돌린 기록

결론: 오픈소스 판정 모델 Laya(0.6.0)를 이 컴퓨터에 띄워 닫는 문구 초안 12건을 실제로 판정했다.
기본 질문에서 모델은 12건 모두 "맞음"이라 답했다. 그래서 규칙 검사가 잡은 틀린 문구 5건과 모두 갈렸다.
질문을 네 번 바꿔 보았다. 가장 나은 시도(`two_lines`)도 12건 가운데 9건만 규칙 판정과 같았다.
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

추정(확인 안 함): 이 모델은 한국어 짧은 칸 값의 글자 차이(날짜 하루, 조치 낱말)를 "같다/다르다"로 가리는 데 약하다.
`two_lines`를 기본 질문으로 바꾸지 않았다. 12건에 맞춰 고른 질문이라 다른 자료에서 나을 근거가 없다.

## 5. 한계

- 값은 모델·검사점 판·서버 판에 묶인다. 판이 바뀌면 값이 달라진다. 결과 파일 `server` 칸에 판을 적었다.
- 결과 파일에 날짜는 적지 않는다. 같은 판이면 같은 파일이 나온다(두 번 돌려 바이트까지 같음을 확인).
- 판정 품질은 12건뿐인 가짜 자료로 본 것이다. 일반 정확도로 읽지 않는다.
- 유료 Jev, 다른 오픈소스(Kev)로는 돌리지 않았다.
- 두 번째 판정기 값은 통과 여부 계산에 쓰지 않는다. 규칙 판정과 갈린 건에 사람 확인 표시만 붙인다.
- `check` 결과의 `second_opinion.model`은 요청한 모델 이름(`jev-latest`)이다. 실제로 답한 이름은 결과 파일 `server.response_model`에 있다.
