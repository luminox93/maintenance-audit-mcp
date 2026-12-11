-- 가짜 상품 정보 검수 저장소 스키마
-- 검수 규칙표(category_rule)는 예제 규칙이며 실제 규제가 아님. 낱말은 모두 지어낸 일반 낱말이다.
-- 검수 기록·정정 기록은 쌓기만 하고 고치거나 지우지 않는다(트리거로 막음).

PRAGMA foreign_keys = ON;

CREATE TABLE category (
    category_id   TEXT PRIMARY KEY,
    category_name TEXT NOT NULL
);

-- 품목군별 검수 규칙: 필수 서류 종류, 필수 표시 칸, 금지 표현
CREATE TABLE category_rule (
    rule_id     INTEGER PRIMARY KEY,
    category_id TEXT NOT NULL REFERENCES category(category_id),
    rule_kind   TEXT NOT NULL CHECK (rule_kind IN ('required_document', 'required_label',
                                                   'banned_phrase')),
    rule_value  TEXT NOT NULL,
    UNIQUE (category_id, rule_kind, rule_value)
);

CREATE TABLE vendor (
    vendor_id TEXT PRIMARY KEY,
    joined_on TEXT NOT NULL
);

CREATE TABLE product (
    product_id    TEXT PRIMARY KEY,
    vendor_id     TEXT NOT NULL REFERENCES vendor(vendor_id),
    category_id   TEXT NOT NULL REFERENCES category(category_id),
    product_name  TEXT NOT NULL,
    copy_text     TEXT NOT NULL,
    registered_at TEXT NOT NULL
);

-- 등록 시스템의 상품 표시 사항(칸 하나 = 행 하나)
CREATE TABLE product_label (
    product_id  TEXT NOT NULL REFERENCES product(product_id),
    label_field TEXT NOT NULL,
    label_value TEXT NOT NULL,
    PRIMARY KEY (product_id, label_field)
);

-- 증빙 서류. valid_until이 기준일보다 앞이면 유효 기간이 지난 서류다.
CREATE TABLE document (
    document_id TEXT PRIMARY KEY,
    product_id  TEXT NOT NULL REFERENCES product(product_id),
    doc_type    TEXT NOT NULL,
    issued_on   TEXT NOT NULL,
    valid_until TEXT NOT NULL
);

CREATE TABLE listing_request (
    request_id    TEXT PRIMARY KEY,
    product_id    TEXT NOT NULL REFERENCES product(product_id),
    requested_at  TEXT NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'rejected')),
    decided_at    TEXT,
    decision_text TEXT
);

CREATE TABLE review_record (
    record_id   INTEGER PRIMARY KEY,
    request_id  TEXT NOT NULL REFERENCES listing_request(request_id),
    reviewed_at TEXT NOT NULL,
    outcome     TEXT NOT NULL CHECK (outcome IN ('approved', 'rejected', 'supplement_requested')),
    reason_code TEXT CHECK (reason_code IN ('missing_document', 'expired_document',
                                            'missing_label', 'banned_phrase')),
    note        TEXT NOT NULL
);

CREATE TABLE review_correction (
    correction_id INTEGER PRIMARY KEY,
    record_id     INTEGER NOT NULL REFERENCES review_record(record_id),
    field         TEXT NOT NULL CHECK (field IN ('outcome', 'reason_code')),
    old_value     TEXT,
    new_value     TEXT,
    reason        TEXT NOT NULL,
    corrected_at  TEXT NOT NULL
);

-- 보완 서류 요청. received_at이 비어 있으면 아직 받지 못했다.
CREATE TABLE supplement_request (
    supplement_id INTEGER PRIMARY KEY,
    request_id    TEXT NOT NULL REFERENCES listing_request(request_id),
    doc_type      TEXT NOT NULL,
    requested_at  TEXT NOT NULL,
    received_at   TEXT
);

-- 운영 시트는 사람이 손으로 쓴 표라서 어긋남을 담을 수 있게 외래 키를 두지 않는다.
CREATE TABLE listing_sheet_row (
    row_no     INTEGER PRIMARY KEY,
    sheet_date TEXT NOT NULL,
    request_id TEXT,
    product_id TEXT NOT NULL,
    vendor_id  TEXT NOT NULL,
    status     TEXT NOT NULL
);

-- 승인·반려 사유 문구 초안. 모두 검수 대기(pending) 요청이다.
CREATE TABLE decision_draft (
    request_id TEXT PRIMARY KEY REFERENCES listing_request(request_id),
    draft_text TEXT NOT NULL,
    drafted_at TEXT NOT NULL
);

-- 칸마다 가장 늦은 정정 값을 덮어쓴 검수 기록
CREATE VIEW v_effective_review AS
WITH latest AS (
    SELECT record_id, field, new_value,
           ROW_NUMBER() OVER (
               PARTITION BY record_id, field
               ORDER BY corrected_at DESC, correction_id DESC
           ) AS rank_no
    FROM review_correction
)
SELECT
    r.record_id,
    r.request_id,
    r.reviewed_at,
    CASE WHEN o.record_id IS NULL THEN r.outcome ELSE o.new_value END AS outcome,
    CASE WHEN c.record_id IS NULL THEN r.reason_code ELSE c.new_value END AS reason_code,
    r.note
FROM review_record AS r
LEFT JOIN latest AS o ON o.record_id = r.record_id AND o.field = 'outcome' AND o.rank_no = 1
LEFT JOIN latest AS c ON c.record_id = r.record_id AND c.field = 'reason_code' AND c.rank_no = 1;

CREATE VIEW v_pending_request AS
SELECT * FROM listing_request WHERE status = 'pending';

-- 불변 트리거
CREATE TRIGGER trg_review_record_no_update BEFORE UPDATE ON review_record
BEGIN SELECT RAISE(ABORT, 'immutable: review_record'); END;
CREATE TRIGGER trg_review_record_no_delete BEFORE DELETE ON review_record
BEGIN SELECT RAISE(ABORT, 'immutable: review_record'); END;
CREATE TRIGGER trg_review_correction_no_update BEFORE UPDATE ON review_correction
BEGIN SELECT RAISE(ABORT, 'immutable: review_correction'); END;
CREATE TRIGGER trg_review_correction_no_delete BEFORE DELETE ON review_correction
BEGIN SELECT RAISE(ABORT, 'immutable: review_correction'); END;

-- 검수 요청은 상태·결정 일시·결정 문구만 바꿀 수 있다.
CREATE TRIGGER trg_listing_request_fixed BEFORE UPDATE ON listing_request
WHEN NEW.request_id IS NOT OLD.request_id
  OR NEW.product_id IS NOT OLD.product_id
  OR NEW.requested_at IS NOT OLD.requested_at
BEGIN SELECT RAISE(ABORT, 'immutable: listing_request'); END;
