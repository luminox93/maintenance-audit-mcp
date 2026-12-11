"""상품 정보 검수 MCP 도구 6개. 모두 읽기 전용이다. 차례는 결과 요약 질문 l1~l6 차례와 같다."""

from .listing_document_status import listing_document_status
from .listing_pending_reviews import listing_pending_reviews
from .listing_product_history import listing_product_history
from .listing_repeat_rejections import listing_repeat_rejections
from .listing_sheet_mismatch import listing_sheet_mismatch
from .listing_supplement_waiting import listing_supplement_waiting

LISTING_TOOLS = (listing_product_history, listing_document_status, listing_pending_reviews,
                 listing_repeat_rejections, listing_sheet_mismatch, listing_supplement_waiting)
LISTING_TOOL_NAMES = tuple(tool.__name__ for tool in LISTING_TOOLS)
