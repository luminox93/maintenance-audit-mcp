// Apps Script와 Node가 같이 쓰는 순수 함수. 시트·네트워크에 접근하지 않는다.
var EQUIPMENT_ID_PATTERN = /^R-\d{3}$/;
var PART_ID_PATTERN = /^P-\d{3}$/;
var TEXT_MAX_LENGTH = 500;
var SHEET_HEADER = ['기록일시', '장비 번호', '증상', '조치', '부품 번호'];

function normalizeText(value) {
  return String(value === undefined || value === null ? '' : value).trim();
}

// 입력 검사. 결과: { ok, errors: [{field, message}], value }
function validateRecord(input) {
  var source = input || {};
  var value = {
    equipmentId: normalizeText(source.equipmentId).toUpperCase(),
    symptom: normalizeText(source.symptom),
    action: normalizeText(source.action),
    partId: normalizeText(source.partId).toUpperCase()
  };
  var errors = [];
  if (!EQUIPMENT_ID_PATTERN.test(value.equipmentId)) {
    errors.push({ field: 'equipmentId', message: '장비 번호는 R-123 꼴이어야 한다.' });
  }
  if (value.symptom === '') {
    errors.push({ field: 'symptom', message: '증상을 적어야 한다.' });
  }
  if (value.action === '') {
    errors.push({ field: 'action', message: '조치를 적어야 한다.' });
  }
  if (value.partId !== '' && !PART_ID_PATTERN.test(value.partId)) {
    errors.push({ field: 'partId', message: '부품 번호는 비우거나 P-123 꼴이어야 한다.' });
  }
  ['symptom', 'action'].forEach(function (field) {
    if (value[field].length > TEXT_MAX_LENGTH) {
      errors.push({ field: field, message: '최대 ' + TEXT_MAX_LENGTH + '자까지 적을 수 있다.' });
    }
  });
  return { ok: errors.length === 0, errors: errors, value: value };
}

// 검사를 통과한 값을 시트 한 줄(배열)로 만든다. 열 순서는 SHEET_HEADER와 같다.
function buildRow(value, now) {
  return [now, value.equipmentId, value.symptom, value.action, value.partId];
}

// 수식으로 해석될 수 있는 글자로 시작하면 앞에 작은따옴표를 붙인다.
function neutralizeFormula(text) {
  return /^[=+\-@]/.test(text) ? "'" + text : text;
}

function buildSafeRow(value, now) {
  var row = buildRow(value, now);
  return row.map(function (cell, index) {
    return index === 0 ? cell : neutralizeFormula(String(cell));
  });
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    EQUIPMENT_ID_PATTERN: EQUIPMENT_ID_PATTERN,
    PART_ID_PATTERN: PART_ID_PATTERN,
    TEXT_MAX_LENGTH: TEXT_MAX_LENGTH,
    SHEET_HEADER: SHEET_HEADER,
    validateRecord: validateRecord,
    buildRow: buildRow,
    buildSafeRow: buildSafeRow,
    neutralizeFormula: neutralizeFormula
  };
}
