# 휴대폰 정비 기록 앱 (Apps Script 예제)

휴대폰 입력 폼에서 구글 시트에 한 줄을 더하는 예제 코드다.

**시험 범위:** 배포해 시험하지 않았음. 순수 함수만 시험함. `logic.js`의 입력 검사와 행 만들기만 Node 시험을 통과했다. `Code.gs`와 `Index.html`은 Apps Script 환경에서 실행하지 않았다.

## 파일

| 파일 | 책임 |
|---|---|
| `logic.js` | 입력 검사, 행 만들기. Apps Script와 Node가 같이 쓴다. |
| `Code.gs` | 웹 앱 진입점(doGet, doPost)과 시트 쓰기. |
| `Index.html` | 휴대폰 폼. 바깥 자원 없음. |
| `appsscript.json` | 실행 권한, 시간대. |
| `logic.test.js` | `node --test` 시험. |

## 입력 규칙

- 장비 번호: `R-` 뒤 숫자 세 자리 (예: `R-012`). 필수.
- 증상, 조치: 필수, 500자 이하.
- 부품 번호: `P-` 뒤 숫자 세 자리. 비워도 된다.

## 설치 차례

1. 구글 시트를 새로 만든다. 주소의 시트 ID를 복사한다.
2. script.google.com에서 새 프로젝트를 만든다.
3. 파일 네 개를 같은 이름으로 만들고 내용을 붙인다: `Code.gs`, `logic.js`(프로젝트 안에서는 `logic.gs` 이름도 된다), `Index.html`, `appsscript.json`(프로젝트 설정에서 매니페스트 보이기를 켠다).
4. `Code.gs`의 `SHEET_ID_PLACEHOLDER` 값을 시트 ID로 바꾼다.
5. 배포 → 새 배포 → 웹 앱. 실행 계정과 접근 범위는 `appsscript.json` 기준이다. 접근 범위를 `ANYONE_ANONYMOUS`로 두면 주소를 아는 누구나 기록할 수 있다. 필요하면 좁힌다.
6. 처음 실행할 때 시트 권한을 승인한다.
7. 배포 주소를 휴대폰에서 연다.

## 시험 실행

```
node --test apps-script/logic.test.js
```

## 알려진 한계

- 시트 열 이름은 처음 쓸 때 `SHEET_HEADER`로 만든다. 열 이름을 바꾸면 기존 시트와 어긋난다.
- `doPost`는 JSON 본문 또는 폼 값을 받는다. 호출 시험은 하지 않았다.
