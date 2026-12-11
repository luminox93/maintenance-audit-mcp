"""내보내기 전용 상수. 비밀 값(토큰)은 여기 두지 않는다."""

from pathlib import Path

# Microsoft identity platform 기기 코드 흐름
# 출처: https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-device-code
LOGIN_BASE = "https://login.microsoftonline.com"
DEVICE_CODE_PATH = "/{tenant}/oauth2/v2.0/devicecode"
TOKEN_PATH = "/{tenant}/oauth2/v2.0/token"
DEVICE_CODE_GRANT = "urn:ietf:params:oauth:grant-type:device_code"
REFRESH_GRANT = "refresh_token"
GRAPH_SCOPES = "Files.ReadWrite offline_access"
PENDING_ERRORS = ("authorization_pending",)
SLOW_DOWN_ERROR = "slow_down"
SLOW_DOWN_EXTRA_SECONDS = 5
TOKEN_EXPIRY_MARGIN_SECONDS = 120

# 환경 변수: 클라이언트 ID는 비밀 값이 아니지만 저장소에 적지 않는다.
CLIENT_ID_ENV = "GRAPH_CLIENT_ID"
TENANT_ENV = "GRAPH_TENANT"
DEFAULT_TENANT = "common"
LINK_SCOPE_ENV = "GRAPH_LINK_SCOPE"
DEFAULT_LINK_SCOPE = "anonymous"
TOKEN_CACHE_ENV = "GRAPH_TOKEN_CACHE"
DEFAULT_TOKEN_CACHE = Path.home() / ".config" / "maintenance-audit" / "graph-token.json"
TOKEN_CACHE_MODE = 0o600

# Microsoft Graph 주소
GRAPH_BASE = "https://graph.microsoft.com/v1.0"
DEFAULT_REMOTE_PATH = "maintenance-audit/pipeline-results.xlsx"
XLSX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
SESSION_HEADER = "workbook-session-id"
HTTP_TIMEOUT_SECONDS = 30

# 통합 문서 시트
SHEET_PIPELINE = "pipeline"
SHEET_MISMATCH = "mismatch"

# 내보내기 방식: workbook = 엑셀 통합 문서 API로 칸 쓰기(회사·학교 계정),
# file = 다 채운 파일을 올리고 다시 내려받아 대조(개인 계정 대체 경로)
MODE_WORKBOOK = "workbook"
MODE_FILE = "file"
MODE_AUTO = "auto"
MODES = (MODE_AUTO, MODE_WORKBOOK, MODE_FILE)

# Tableau Public용 CSV
TABLEAU_DIR = "build/tableau"
TABLEAU_RECURRENCE = "recurrence.csv"
TABLEAU_MISMATCH = "mismatch.csv"
TABLEAU_PIPELINE = "pipeline_stages.csv"
TABLEAU_CLOSE_TEXT = "close_text_failures.csv"

# 파이프라인 단계 이름과 순서(긴 꼴 표의 stage 칸)
SCENARIO_WITH_CHECK = "with_check"
SCENARIO_WITHOUT_CHECK = "without_check"
