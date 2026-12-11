const test = require('node:test');
const assert = require('node:assert/strict');
const {
  validateRecord, buildRow, buildSafeRow, SHEET_HEADER, TEXT_MAX_LENGTH,
  checkCapacity, MAX_DATA_ROWS, countDailyRequest, DAILY_REQUEST_LIMIT,
  recordFingerprint, checkDuplicate
} = require('./logic.js');

const good = { equipmentId: 'R-012', symptom: '소음', action: '교체', partId: 'P-345' };

test('올바른 입력은 통과하고 앞뒤 공백과 소문자를 정리한다', () => {
  const result = validateRecord({ ...good, equipmentId: ' r-012 ', partId: 'p-345' });
  assert.equal(result.ok, true);
  assert.deepEqual(result.value, good);
});

test('부품 번호는 비워도 통과한다', () => {
  assert.equal(validateRecord({ ...good, partId: '' }).ok, true);
});

test('장비 번호 꼴이 틀리면 장비 번호 오류만 낸다', () => {
  for (const bad of ['R-12', 'R-1234', 'X-123', '']) {
    const result = validateRecord({ ...good, equipmentId: bad });
    assert.deepEqual(result.errors.map((e) => e.field), ['equipmentId']);
  }
});

test('부품 번호 꼴이 틀리면 부품 번호 오류를 낸다', () => {
  const result = validateRecord({ ...good, partId: 'P-12' });
  assert.deepEqual(result.errors.map((e) => e.field), ['partId']);
});

test('증상과 조치가 비어 있거나 너무 길면 오류를 낸다', () => {
  const result = validateRecord({ ...good, symptom: '  ', action: 'a'.repeat(TEXT_MAX_LENGTH + 1) });
  assert.deepEqual(result.errors.map((e) => e.field), ['symptom', 'action']);
});

test('입력이 없어도 예외 없이 오류를 돌려준다', () => {
  assert.equal(validateRecord(undefined).ok, false);
  assert.equal(validateRecord(null).errors.length, 3);
});

test('행은 머리글 열 순서와 같다', () => {
  const now = new Date(0);
  const row = buildRow(good, now);
  assert.equal(row.length, SHEET_HEADER.length);
  assert.deepEqual(row, [now, 'R-012', '소음', '교체', 'P-345']);
});

test('수식 글자로 시작하는 입력은 작은따옴표로 막는다', () => {
  const row = buildSafeRow({ ...good, symptom: '=1+1', action: '@x' }, new Date(0));
  assert.equal(row[2], "'=1+1");
  assert.equal(row[3], "'@x");
  assert.equal(row[1], 'R-012');
});

test('기록 줄 수가 상한에 이르면 받지 않는다', () => {
  assert.equal(checkCapacity(MAX_DATA_ROWS - 1).ok, true);
  assert.equal(checkCapacity(MAX_DATA_ROWS).ok, false);
});

test('하루 요청 수는 상한까지만 받고 날이 바뀌면 다시 센다', () => {
  const full = { day: '2026-01-01', count: DAILY_REQUEST_LIMIT - 1 };
  const last = countDailyRequest(full, '2026-01-01');
  assert.equal(last.ok, true);
  assert.equal(countDailyRequest(last.next, '2026-01-01').ok, false);
  assert.deepEqual(countDailyRequest(last.next, '2026-01-02').next, { day: '2026-01-02', count: 1 });
  assert.equal(countDailyRequest(null, '2026-01-01').next.count, 1);
});

test('바로 앞과 같은 내용은 막고 한 칸이라도 다르면 받는다', () => {
  const first = recordFingerprint(good);
  assert.equal(checkDuplicate(first, recordFingerprint({ ...good })).ok, false);
  assert.equal(checkDuplicate(first, recordFingerprint({ ...good, partId: '' })).ok, true);
  assert.equal(checkDuplicate(null, first).ok, true);
});
