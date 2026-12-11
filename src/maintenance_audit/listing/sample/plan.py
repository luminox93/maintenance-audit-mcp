"""상품 40개의 역할·품목군·공급사·지난 반려 이력을 정한다.

역할이 심을 것(틀린 검수 판정, 보류, 반복 반려, 정정)을 정한다.
반복 반려(같은 공급사·같은 사유 3건 이상)는 V-05 금지 표현 하나뿐이고,
그중 1건은 정정 기록을 반영해야만 금지 표현이 된다.
다른 공급사는 같은 사유가 2건을 넘지 않게 둔다.
"""

# (역할, 품목군, 공급사, 지난 반려 사유 또는 None)
ROLE_TABLE = (
    # 검수 대기 + 판정 문구 초안 14건
    ("ok_approve", "C-01", "V-01", "missing_document"),
    ("ok_approve", "C-02", "V-02", None),
    ("ok_approve", "C-03", "V-03", "banned_phrase"),
    ("ok_approve", "C-04", "V-04", None),
    ("ok_reject_missing_label", "C-02", "V-06", None),
    ("ok_reject_expired_document", "C-03", "V-07", None),
    ("wrong_expired_document", "C-01", "V-08", None),
    ("wrong_other_product_document", "C-02", "V-01", None),
    ("wrong_missing_label", "C-03", "V-02", None),
    ("wrong_banned_phrase", "C-04", "V-03", None),
    ("wrong_wrong_category", "C-05", "V-04", None),
    ("wrong_reason_mismatch", "C-05", "V-06", "missing_label"),
    ("hold_supplement_pending", "C-04", "V-07", None),
    ("hold_repeat_rejection", "C-02", "V-05", "banned_phrase"),
    # 검수 대기, 초안 없음 2건
    ("pending_plain", "C-01", "V-08", None),
    ("pending_plain", "C-03", "V-02", None),
    # 승인 20건
    ("approved", "C-01", "V-05", "banned_phrase"),
    ("approved_corrected", "C-02", "V-05", "missing_label"),
    ("approved", "C-03", "V-01", "missing_document"),
    ("approved", "C-04", "V-03", "banned_phrase"),
    ("approved", "C-05", "V-06", "missing_label"),
    ("approved", "C-01", "V-02", "expired_document"),
    ("approved", "C-02", "V-04", "expired_document"),
    ("approved", "C-03", "V-07", "missing_document"),
    ("approved_supplemented", "C-04", "V-08", None),
    ("approved_supplemented", "C-05", "V-01", None),
    ("approved_other_phrase", "C-03", "V-03", None),
    ("approved", "C-05", "V-01", None),
    ("approved", "C-01", "V-03", None),
    ("approved", "C-02", "V-06", None),
    ("approved", "C-04", "V-08", None),
    ("approved", "C-05", "V-02", None),
    ("approved", "C-01", "V-04", None),
    ("approved", "C-02", "V-07", None),
    ("approved", "C-04", "V-06", None),
    ("approved", "C-05", "V-08", None),
    # 반려 4건(지금도 결함이 남아 있음)
    ("rejected_missing_label", "C-01", "V-02", None),
    ("rejected_banned_phrase", "C-02", "V-04", None),
    ("rejected_expired_corrected", "C-03", "V-08", None),
    ("rejected_missing_label", "C-04", "V-07", None),
)

# 상품 원자료에 심는 결함
DEFECT_BY_ROLE = {
    "ok_reject_missing_label": "missing_label",
    "ok_reject_expired_document": "expired_document",
    "wrong_expired_document": "expired_document",
    "wrong_missing_label": "missing_label",
    "wrong_banned_phrase": "banned_phrase",
    "wrong_wrong_category": "missing_document",
    "wrong_reason_mismatch": "missing_label",
    "hold_supplement_pending": "missing_document",
    "rejected_missing_label": "missing_label",
    "rejected_banned_phrase": "banned_phrase",
    "rejected_expired_corrected": "expired_document",
}

# 판정 문구 초안: (결정, 반려 사유, 문구에 적는 품목군 바꾸기)
DRAFT_BY_ROLE = {
    "ok_approve": ("approve", None, None),
    "ok_reject_missing_label": ("reject", "missing_label", None),
    "ok_reject_expired_document": ("reject", "expired_document", None),
    "wrong_expired_document": ("approve", None, None),
    "wrong_other_product_document": ("approve", None, None),
    "wrong_missing_label": ("approve", None, None),
    "wrong_banned_phrase": ("approve", None, None),
    "wrong_wrong_category": ("approve", None, "C-01"),
    "wrong_reason_mismatch": ("reject", "banned_phrase", None),
    "hold_supplement_pending": ("approve", None, None),
    "hold_repeat_rejection": ("approve", None, None),
}

# 틀린 초안이 검사에서 받아야 할 실패 코드(정답). 품목군 잘못 적용은 진짜 품목군의 빠진 서류도 드러난다.
EXPECTED_FAILURES = {
    "wrong_expired_document": ["expired_document"],
    "wrong_other_product_document": ["other_product_document"],
    "wrong_missing_label": ["missing_label"],
    "wrong_banned_phrase": ["banned_phrase"],
    "wrong_wrong_category": ["wrong_category", "missing_document"],
    "wrong_reason_mismatch": ["reason_mismatch"],
}

HOLD_BY_ROLE = {"hold_supplement_pending": "supplement_pending",
                "hold_repeat_rejection": "repeat_rejection"}

# 정정: 역할 → (처음 적은 사유, 정정한 사유). 앞은 지난 반려, 뒤는 마지막 반려 기록.
EARLIER_CORRECTION = {"approved_corrected": ("missing_label", "banned_phrase")}
LATEST_CORRECTION = {"rejected_expired_corrected": ("missing_label", "expired_document")}

FOREIGN_PHRASE = {"approved_other_phrase": "최고 효과"}  # 다른 품목군(C-05)의 금지 표현


def latest_status(role):
    if role.startswith("rejected"):
        return "rejected"
    if role.startswith("approved"):
        return "approved"
    return "pending"


def latest_reject_reason(role):
    """마지막 반려 기록의 정정 반영 사유."""
    if role in LATEST_CORRECTION:
        return LATEST_CORRECTION[role][1]
    return DEFECT_BY_ROLE.get(role) if latest_status(role) == "rejected" else None
