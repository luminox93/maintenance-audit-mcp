"""저장소 전체가 함께 쓰는 상수. 값은 만들기 약속 3절을 따른다."""

SEED = 20250101
DATA_START_DATE = "2025-01-01"
DATA_DAYS = 90
DEMO_AS_OF = "2025-03-31"
RECURRENCE_WINDOW_DAYS = 10

DB_PATH_ENV = "MAINTENANCE_AUDIT_DB"
DEFAULT_DB_PATH = "data/maintenance.db"

EQUIPMENT_ID_RE = r"^R-\d{3}$"
REQUEST_ID_RE = r"^T-\d{4}$"
PART_ID_RE = r"^P-\d{3}$"
PART_REQUEST_NO_RE = r"^PR-\d{4}$"

CLOSE_TEXT_SEPARATOR = " | "
NO_PART_LABEL = "없음"

SYMPTOMS = ("바퀴 소음", "충전 실패", "센서 오류", "벨트 마모", "배터리 저하", "통신 끊김")
LOCATIONS = ("보관함 A", "보관함 B", "작업대 1", "작업대 2", "장비 장착")
STORAGE_LOCATIONS = LOCATIONS[:2]
WORKBENCH_LOCATIONS = LOCATIONS[2:4]
MOUNTED_LOCATION = LOCATIONS[4]

# 질의 이름 → sql/queries 안 파일 이름(확장자 뺌)
QUERY_EQUIPMENT_HISTORY = "01_equipment_history"
QUERY_PART_LOCATION = "02_part_location"
QUERY_RECURRENCE = "03_recurrence"
QUERY_SHEET_MISMATCH = "04_sheet_mismatch"
QUERY_WAITING_PARTS = "05_waiting_parts"

MISMATCH_KINDS = ("missing_in_sheet", "unknown_request", "equipment_mismatch", "status_mismatch")
WRONG_CLOSE_TEXT_KINDS = ("wrong_equipment", "wrong_symptom", "wrong_action", "wrong_part", "wrong_date")
HOLD_REASONS = ("recurrence", "waiting_part")


def format_close_text(equipment_id, symptom, action, part_id, performed_date):
    """닫는 문구 꼴: 장비 | 증상 | 조치 | 부품 또는 없음 | 정비 날짜."""
    fields = (equipment_id, symptom, action, part_id or NO_PART_LABEL, performed_date)
    return CLOSE_TEXT_SEPARATOR.join(fields)

# 판정·검사 파이프라인
PIPELINE_BUILD_DIR = "build"
PIPELINE_DB_NAME = "pipeline.db"
PIPELINE_WITHOUT_CHECK_DB_NAME = "pipeline_without_check.db"
CLOSE_TEXT_FIELD_COUNT = 5
MALFORMED_CLOSE_TEXT = "malformed_text"
VERDICT_CLOSE = "close"
VERDICT_HOLD = "hold"

# 두 번째 판정기(선택 기능, 기본 꺼짐). 주소 환경 변수가 있을 때만 호출한다.
SECOND_OPINION_PATH = "/v1/systemone"
SECOND_OPINION_URL_ENV = "SECOND_OPINION_BASE_URL"
SECOND_OPINION_KEY_ENV = "SECOND_OPINION_API_KEY"
SECOND_OPINION_MODEL_ENV = "SECOND_OPINION_MODEL"
SECOND_OPINION_DEFAULT_MODEL = "jev-latest"
SECOND_OPINION_QUESTION = "agrees"
SECOND_OPINION_YES_THRESHOLD = 0.5
SECOND_OPINION_TIMEOUT_SECONDS = 10
SECOND_OPINION_INSTRUCTIONS = (
    "Does the closing text agree with the record in `state` for equipment, "
    "symptom, action, part, and date?"
)

# MCP 서버(만들기 약속 6절)
SERVER_NAME = "maintenance-audit"
RECURRENCE_WINDOW_MIN_DAYS = 1
RECURRENCE_WINDOW_MAX_DAYS = 60
DATE_RE = r"^\d{4}-\d{2}-\d{2}$"
INVALID_INPUT_ERROR = "invalid_input"
