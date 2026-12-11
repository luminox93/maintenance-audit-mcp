"""평가 묶음 낱말 목록. 기존 생성기의 증상·조치·부품 낱말을 다시 쓰고 장비·부품 수를 늘린다.

PARAPHRASES·SPELLING_VARIANTS 가운데 일부는 정규화 검사기 사전(normalize.py)에 없다.
규칙이 낱말이 겹치지 않는 말 바꿔 쓰기를 놓치는 꼴을 재기 위해서다.
"""

from ..constants import SYMPTOMS
from ..sample.catalog import NO_PART_ACTIONS

EQUIPMENT_COUNT = 60
PART_COUNT = 90
EQUIPMENT_IDS = tuple(f"R-{n:03d}" for n in range(1, EQUIPMENT_COUNT + 1))

# 기존 6종 + 6종. 증상마다 (부품 이름들, 부품 없는 조치 둘)
EXTRA_SYMPTOMS = {
    "바퀴 미끄러짐": (("구동 바퀴",), ("바퀴 표면 청소", "바닥 이물질 제거")),
    "경로 표식 이탈": (("바닥 카메라",), ("표식 다시 붙임", "카메라 렌즈 청소")),
    "범퍼 충돌": (("범퍼",), ("범퍼 위치 조정", "범퍼 나사 조임")),
    "리프트 오류": (("리프트 모터",), ("리프트 재보정", "리프트 레일 청소")),
    "비상 정지": (("비상 스위치",), ("비상 스위치 복귀", "안전 설정 초기화")),
    "모터 과열": (("냉각 팬",), ("냉각 팬 청소", "모터 휴지 뒤 재시작")),
}
BASE_PARTS = {
    "바퀴 소음": ("바퀴 모터", "바퀴 베어링"), "충전 실패": ("충전 모듈", "충전 단자"),
    "센서 오류": ("센서",), "벨트 마모": ("벨트",), "배터리 저하": ("배터리",),
    "통신 끊김": ("안테나",),
}
SYMPTOM_PARTS = {**BASE_PARTS, **{s: v[0] for s, v in EXTRA_SYMPTOMS.items()}}
SYMPTOM_ACTIONS = {**NO_PART_ACTIONS, **{s: v[1] for s, v in EXTRA_SYMPTOMS.items()}}
ALL_SYMPTOMS = tuple(SYMPTOMS) + tuple(EXTRA_SYMPTOMS)
FIELD_RECOVERY = "그 자리 복구"  # 부품 없이 그 자리에서 되살림

# 부품 번호 → 이름. 이름 목록을 차례로 돌려 붙인다(같은 이름 여러 번호).
_PART_NAME_CYCLE = tuple(name for s in ALL_SYMPTOMS for name in SYMPTOM_PARTS[s])
PART_NAMES = {f"P-{n:03d}": _PART_NAME_CYCLE[(n - 1) % len(_PART_NAME_CYCLE)]
              for n in range(1, PART_COUNT + 1)}
PARTS_BY_NAME = {}
for _pid, _name in PART_NAMES.items():
    PARTS_BY_NAME.setdefault(_name, []).append(_pid)

# 같은 원인을 다른 낱말로 적은 말(뒤 티켓·말 바꿔 쓰기 문구에 씀)
PARAPHRASES = {
    "바퀴 소음": ("주행 중 바퀴 쪽에서 끽끽거림", "구동부 이상음"),
    "충전 실패": ("충전소에 붙어도 전류가 안 들어감", "도킹 뒤 충전 진행 안 됨"),
    "센서 오류": ("감지 값이 튀어 멈춤", "거리 측정 값 이상"),
    "벨트 마모": ("벨트 가장자리 닳음", "구동 띠 해짐"),
    "배터리 저하": ("잔량이 빨리 떨어짐", "전원 유지 시간 짧아짐"),
    "통신 끊김": ("서버와 연결이 자꾸 끊어짐", "무선 신호 놓침"),
    "바퀴 미끄러짐": ("구동 바퀴 헛돌아 정지", "회전 중 바퀴 헛돎"),
    "경로 표식 이탈": ("바닥 표식 못 읽고 멈춤", "길 표식 벗어나 대기"),
    "범퍼 충돌": ("앞쪽이 선반에 부딪힘", "주행 중 들이받음"),
    "리프트 오류": ("들어 올리기 동작 멈춤", "승강부 움직임 이상"),
    "비상 정지": ("안전 정지 걸림", "급정지 뒤 움직이지 않음"),
    "모터 과열": ("구동부 온도 높음 경고", "모터 뜨거워 멈춤"),
}
# 조치를 같은 뜻 다른 말로(맞는 문구의 말 바꿔 쓰기)
ACTION_PARAPHRASES = {"교체": "새것으로 바꿈", "청소": "닦아 냄", "재보정": "다시 맞춤",
                      "초기화": "처음 값으로 돌림", "점검": "살펴봄", "조정": "다시 맞춤"}

# 낱말 → 다른 철자. 앞 셋은 정규화 사전에도 있고, 뒤 둘은 없다.
SPELLING_VARIANTS = {"배터리": "바테리", "센서": "센써", "모터": "모타",
                     "벨트": "밸트", "안테나": "안태나"}

# 원문에 없는 원인·조치 덧붙임에 쓰는 말
ADDED_CAUSES = ("모터 과열", "베어링 마모", "펌웨어 오류", "케이블 헐거움", "먼지 쌓임")
ADDED_ACTIONS = ("케이블 다시 꽂음", "펌웨어 다시 설치", "나사 조임", "윤활유 보충")

# 활동 기록의 "교체 필요" 한 줄(외국어). {part}에 부품 번호가 들어간다.
FOREIGN_NEED_LINES = ("Part {part} needs to be replaced", "Replacement of {part} required",
                      "需要更换部件 {part}")
NEUTRAL_LOG_LINES = ("담당 지정", "확인 중", "사진 올림", "진행 단계 바꿈")
NEGATED_NEED_LINES = ("{part} 교체 필요 없음 확인", "점검 결과 {part} 교체는 필요하지 않음")
