-- 가짜 정비 기록 저장소 스키마
-- 정비 기록·정정 기록·부품 이동은 쌓기만 하고 고치거나 지우지 않는다(트리거로 막음).

PRAGMA foreign_keys = ON;

CREATE TABLE equipment (
    equipment_id    TEXT PRIMARY KEY,
    in_service_date TEXT NOT NULL
);

CREATE TABLE maintenance_request (
    request_id   TEXT PRIMARY KEY,
    equipment_id TEXT NOT NULL REFERENCES equipment(equipment_id),
    opened_at    TEXT NOT NULL,
    symptom      TEXT NOT NULL,
    status       TEXT NOT NULL CHECK (status IN ('open', 'closed')),
    closed_at    TEXT,
    close_text   TEXT
);

CREATE TABLE part (
    part_id   TEXT PRIMARY KEY,
    part_name TEXT NOT NULL
);

CREATE TABLE maintenance_record (
    record_id    INTEGER PRIMARY KEY,
    request_id   TEXT NOT NULL REFERENCES maintenance_request(request_id),
    equipment_id TEXT NOT NULL REFERENCES equipment(equipment_id),
    performed_at TEXT NOT NULL,
    action       TEXT NOT NULL,
    part_id      TEXT REFERENCES part(part_id)
);

CREATE TABLE correction (
    correction_id INTEGER PRIMARY KEY,
    record_id     INTEGER NOT NULL REFERENCES maintenance_record(record_id),
    field         TEXT NOT NULL CHECK (field IN ('action', 'part_id', 'performed_at')),
    old_value     TEXT,
    new_value     TEXT,
    reason        TEXT NOT NULL,
    corrected_at  TEXT NOT NULL
);

CREATE TABLE part_movement (
    movement_id   INTEGER PRIMARY KEY,
    part_id       TEXT NOT NULL REFERENCES part(part_id),
    from_location TEXT,
    to_location   TEXT NOT NULL,
    equipment_id  TEXT REFERENCES equipment(equipment_id),
    moved_at      TEXT NOT NULL
);

CREATE TABLE part_request (
    request_no   TEXT PRIMARY KEY,
    part_id      TEXT NOT NULL REFERENCES part(part_id),
    request_id   TEXT NOT NULL REFERENCES maintenance_request(request_id),
    requested_at TEXT NOT NULL,
    status       TEXT NOT NULL CHECK (status IN ('requested', 'shipped', 'received')),
    received_at  TEXT
);

-- 정비 시트는 사람이 손으로 쓴 표라서 어긋남을 담을 수 있게 외래 키를 두지 않는다.
CREATE TABLE sheet_row (
    row_no       INTEGER PRIMARY KEY,
    sheet_date   TEXT NOT NULL,
    equipment_id TEXT NOT NULL,
    request_id   TEXT,
    symptom      TEXT NOT NULL,
    action       TEXT NOT NULL,
    part_id      TEXT,
    status       TEXT NOT NULL
);

CREATE TABLE close_draft (
    request_id TEXT PRIMARY KEY REFERENCES maintenance_request(request_id),
    draft_text TEXT NOT NULL,
    drafted_at TEXT NOT NULL
);

-- 칸마다 가장 늦은 정정 값을 덮어쓴 정비 기록
CREATE VIEW v_effective_record AS
WITH latest AS (
    SELECT record_id, field, new_value,
           ROW_NUMBER() OVER (
               PARTITION BY record_id, field
               ORDER BY corrected_at DESC, correction_id DESC
           ) AS rank_no
    FROM correction
)
SELECT
    m.record_id,
    m.request_id,
    m.equipment_id,
    CASE WHEN p.record_id IS NULL THEN m.performed_at ELSE p.new_value END AS performed_at,
    CASE WHEN a.record_id IS NULL THEN m.action ELSE a.new_value END AS action,
    CASE WHEN q.record_id IS NULL THEN m.part_id ELSE q.new_value END AS part_id
FROM maintenance_record AS m
LEFT JOIN latest AS p ON p.record_id = m.record_id AND p.field = 'performed_at' AND p.rank_no = 1
LEFT JOIN latest AS a ON a.record_id = m.record_id AND a.field = 'action' AND a.rank_no = 1
LEFT JOIN latest AS q ON q.record_id = m.record_id AND q.field = 'part_id' AND q.rank_no = 1;

-- 부품마다 가장 늦은 이동 한 줄
CREATE VIEW v_part_location AS
WITH ranked AS (
    SELECT part_id, to_location, equipment_id, moved_at,
           ROW_NUMBER() OVER (
               PARTITION BY part_id ORDER BY moved_at DESC, movement_id DESC
           ) AS rank_no
    FROM part_movement
)
SELECT p.part_id, p.part_name, r.to_location AS location, r.equipment_id, r.moved_at
FROM part AS p
JOIN ranked AS r ON r.part_id = p.part_id AND r.rank_no = 1;

CREATE VIEW v_open_request AS
SELECT * FROM maintenance_request WHERE status = 'open';

-- 불변 트리거
CREATE TRIGGER trg_maintenance_record_no_update BEFORE UPDATE ON maintenance_record
BEGIN SELECT RAISE(ABORT, 'immutable: maintenance_record'); END;
CREATE TRIGGER trg_maintenance_record_no_delete BEFORE DELETE ON maintenance_record
BEGIN SELECT RAISE(ABORT, 'immutable: maintenance_record'); END;
CREATE TRIGGER trg_correction_no_update BEFORE UPDATE ON correction
BEGIN SELECT RAISE(ABORT, 'immutable: correction'); END;
CREATE TRIGGER trg_correction_no_delete BEFORE DELETE ON correction
BEGIN SELECT RAISE(ABORT, 'immutable: correction'); END;
CREATE TRIGGER trg_part_movement_no_update BEFORE UPDATE ON part_movement
BEGIN SELECT RAISE(ABORT, 'immutable: part_movement'); END;
CREATE TRIGGER trg_part_movement_no_delete BEFORE DELETE ON part_movement
BEGIN SELECT RAISE(ABORT, 'immutable: part_movement'); END;

-- 정비 요청은 상태·닫은 일시·닫는 문구만 바꿀 수 있다.
CREATE TRIGGER trg_maintenance_request_fixed BEFORE UPDATE ON maintenance_request
WHEN NEW.request_id IS NOT OLD.request_id
  OR NEW.equipment_id IS NOT OLD.equipment_id
  OR NEW.opened_at IS NOT OLD.opened_at
  OR NEW.symptom IS NOT OLD.symptom
BEGIN SELECT RAISE(ABORT, 'immutable: maintenance_request'); END;
