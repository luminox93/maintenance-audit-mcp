"""검수 판정 문구 꼴: 상품 | 품목군 | 승인·반려 | 반려 사유 또는 없음 | 서류 번호(쉼표) 또는 없음.

예: S-0007 | C-02 | 승인 | 없음 | D-0013,D-0014
    S-0011 | C-03 | 반려 | 금지 표현 | D-0021
"""

from dataclasses import dataclass

from ..constants import (
    CLOSE_TEXT_SEPARATOR,
    DECISION_LABELS,
    DECISION_TEXT_FIELD_COUNT,
    DOCUMENT_ID_JOINER,
    NONE_LABEL,
    REJECT_REASONS,
    VERDICT_APPROVE,
)

SEPARATOR = CLOSE_TEXT_SEPARATOR
_VERDICT_BY_LABEL = {label: verdict for verdict, label in DECISION_LABELS.items()}
_REASON_BY_LABEL = {label: code for code, label in REJECT_REASONS.items()}


@dataclass(frozen=True)
class DecisionText:
    product_id: str
    category_id: str
    verdict: str
    reason_code: str | None
    document_ids: tuple[str, ...]


def format_decision_text(product_id, category_id, verdict, reason_code, document_ids):
    fields = (
        product_id,
        category_id,
        DECISION_LABELS[verdict],
        REJECT_REASONS[reason_code] if reason_code else NONE_LABEL,
        DOCUMENT_ID_JOINER.join(document_ids) if document_ids else NONE_LABEL,
    )
    return SEPARATOR.join(fields)


def parse_decision_text(text):
    """문구를 나눈다. 칸 수·결정 말·사유 말이 틀리거나 승인에 사유, 반려에 사유 없음이면 None."""
    fields = (text or "").split(SEPARATOR)
    if len(fields) != DECISION_TEXT_FIELD_COUNT:
        return None
    product_id, category_id, decision, reason, documents = fields
    verdict = _VERDICT_BY_LABEL.get(decision)
    reason_code = None if reason == NONE_LABEL else _REASON_BY_LABEL.get(reason)
    if verdict is None or (reason != NONE_LABEL and reason_code is None):
        return None
    if (verdict == VERDICT_APPROVE) != (reason_code is None):
        return None
    document_ids = () if documents == NONE_LABEL else tuple(documents.split(DOCUMENT_ID_JOINER))
    return DecisionText(product_id, category_id, verdict, reason_code, document_ids)
