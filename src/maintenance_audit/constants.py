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
SECOND_OPINION_PATH_ENV = "SECOND_OPINION_PATH"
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

# 두 번째 분야: 상품 정보 검수 예제(listing). 자료는 모두 지어낸 것이고 규칙도 예제 규칙이다.
LISTING_SEED = SEED
LISTING_DB_PATH_ENV = "LISTING_AUDIT_DB"
LISTING_DEFAULT_DB_PATH = "data/listing.db"
LISTING_SQL_DIR = "sql/listing"
LISTING_FIXTURE_DIR = "data/fixtures/listing"

PRODUCT_ID_RE = r"^S-\d{4}$"
VENDOR_ID_RE = r"^V-\d{2}$"
CATEGORY_ID_RE = r"^C-\d{2}$"
DOCUMENT_ID_RE = r"^D-\d{4}$"
LISTING_REQUEST_ID_RE = r"^L-\d{4}$"

QUERY_PRODUCT_REVIEW_HISTORY = "01_product_review_history"
QUERY_DOCUMENT_STATUS = "02_document_status"
QUERY_REPEAT_REJECTION = "03_repeat_rejection"
QUERY_LISTING_SHEET_MISMATCH = "04_sheet_mismatch"
QUERY_SUPPLEMENT_WAITING = "05_supplement_waiting"

RULE_KINDS = ("required_document", "required_label", "banned_phrase")
DOCUMENT_STATES = ("valid", "expired")
REQUEST_STATUSES = ("pending", "approved", "rejected")
REVIEW_OUTCOMES = ("approved", "rejected", "supplement_requested")
# 반려 사유 코드 → 검수 판정 문구에 쓰는 말
REJECT_REASONS = {
    "missing_document": "필수 서류 없음",
    "expired_document": "서류 유효 기간 지남",
    "missing_label": "필수 표시 칸 빠짐",
    "banned_phrase": "금지 표현",
}
LISTING_MISMATCH_KINDS = ("missing_in_sheet", "unknown_request", "product_mismatch",
                          "status_mismatch")
# 심은 틀린 검수 판정 6종. 검사 실패 코드는 이 6종 + missing_document + malformed_text.
WRONG_DECISION_KINDS = ("expired_document", "other_product_document", "missing_label",
                        "banned_phrase", "wrong_category", "reason_mismatch")
LISTING_FAILURE_KINDS = WRONG_DECISION_KINDS + ("missing_document", MALFORMED_CLOSE_TEXT)
LISTING_HOLD_REASONS = ("supplement_pending", "repeat_rejection")
VERDICT_APPROVE = "approve"
VERDICT_REJECT = "reject"
DECISION_LABELS = {VERDICT_APPROVE: "승인", VERDICT_REJECT: "반려"}
DECISION_TEXT_FIELD_COUNT = 5
DOCUMENT_ID_JOINER = ","
NONE_LABEL = "없음"
# 같은 공급사·같은 반려 사유가 이 수 이상이면 반복 반려로 보고 판정을 보류한다.
REPEAT_REJECT_MIN_COUNT = 3
REPEAT_REJECT_COUNT_RANGE = (1, 10)
LISTING_PIPELINE_DB_NAME = "listing_pipeline.db"
LISTING_PIPELINE_WITHOUT_CHECK_DB_NAME = "listing_pipeline_without_check.db"
NOTE_PIPELINE_EXECUTED = "파이프라인 실행"
LISTING_DEMO_PRODUCT_ID = "S-0031"  # 지난 반려 1건이 정정 기록으로 금지 표현이 된 상품

# 대량 평가 묶음(evalset). 자료는 모두 지어낸 것이다.
EVALSET_SEED = 20250401
EVALSET_DIR = "data/fixtures/evalset"
EVALSET_DEV_SHARE = 0.3  # 개발용 몫. 나머지가 평가용이고 성적은 평가용만 보고한다.
EVAL_WATCH_DAYS = 7  # 닫은 뒤 같은 오류 재발을 보는 기간(일)
EVAL_TRUTHS = ("correct", "wrong", "ambiguous")
EVAL_PREDICTIONS = ("correct", "wrong", "unknown")
EVAL_MAX_CONCURRENCY = 4
EVAL_BUDGET_USD = 2.0
