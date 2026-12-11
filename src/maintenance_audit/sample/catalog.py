"""가짜 데이터의 고정 목록: 장비·부품·조치 낱말과 일시 계산."""

from datetime import date, datetime, timedelta

from ..constants import DATA_START_DATE, SYMPTOMS

EQUIPMENT_IDS = tuple(f"R-{n:03d}" for n in range(1, 11))

# 부품 낱개 15개. 이름은 증상과 짝을 이룬다.
PART_NAMES = {
    "P-001": "바퀴 모터", "P-002": "바퀴 모터", "P-003": "충전 모듈",
    "P-004": "센서", "P-005": "벨트", "P-006": "배터리",
    "P-007": "바퀴 모터", "P-008": "안테나", "P-009": "센서",
    "P-010": "벨트", "P-011": "배터리", "P-012": "센서",
    "P-013": "바퀴 베어링", "P-014": "바퀴 모터", "P-015": "센서",
}

PART_SYMPTOM = {
    "바퀴 모터": "바퀴 소음", "바퀴 베어링": "바퀴 소음", "충전 모듈": "충전 실패",
    "센서": "센서 오류", "벨트": "벨트 마모", "배터리": "배터리 저하", "안테나": "통신 끊김",
}

# 부품을 쓰지 않는 조치. 증상마다 두 가지(정정·틀린 문구를 심을 때 서로 바꿔 쓴다).
NO_PART_ACTIONS = {
    "바퀴 소음": ("바퀴 청소", "바퀴 정렬 점검"),
    "충전 실패": ("충전 단자 청소", "충전 설정 초기화"),
    "센서 오류": ("센서 재보정", "센서 창 청소"),
    "벨트 마모": ("벨트 장력 조정", "벨트 정렬"),
    "배터리 저하": ("배터리 점검", "배터리 완전 충전"),
    "통신 끊김": ("통신 모듈 재시작", "통신 설정 초기화"),
}
assert set(NO_PART_ACTIONS) == set(SYMPTOMS)

START = datetime.fromisoformat(f"{DATA_START_DATE}T00:00:00")


def part_symptom(part_id):
    return PART_SYMPTOM[PART_NAMES[part_id]]


def replace_action(part_id):
    return f"{PART_NAMES[part_id]} 교체"


def first_check_action(symptom):
    return f"{symptom} 점검"


def at(day, hour, minute=0):
    """자료 시작일로부터 day일째 hour:minute 일시."""
    return START + timedelta(days=day, hours=hour, minutes=minute)


def fmt(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%S")


def day_of(moment_text):
    return moment_text[:10]


def shift_date(date_text, days):
    return (date.fromisoformat(date_text) + timedelta(days=days)).isoformat()
