// 구글 시트에 한 줄 더하는 웹 앱. 시트에 묶인(container-bound) 스크립트로 배포한다.
// 순수 함수(입력 검사, 한도 판단)는 logic.js에 있다.
var SHEET_NAME = '기록';
var DAILY_COUNT_KEY = 'dailyRequestCount';
var LAST_FINGERPRINT_KEY = 'lastFingerprint';
var LOCK_WAIT_MS = 10000;

function doGet() {
  return HtmlService.createHtmlOutputFromFile('Index')
    .setTitle('정비 기록')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

function doPost(event) {
  var input = parseBody(event);
  return jsonOutput(appendRecord(input));
}

// Index.html이 google.script.run으로 부르는 함수.
function submitRecord(input) {
  return appendRecord(input);
}

function parseBody(event) {
  try {
    var body = event && event.postData && event.postData.contents;
    return body ? JSON.parse(body) : (event && event.parameter) || {};
  } catch (error) {
    return {};
  }
}

// 차례: 하루 요청 수 → 입력 검사 → 행 수 상한 → 연속 같은 내용 → 쓰기.
function appendRecord(input) {
  var lock = LockService.getScriptLock();
  lock.waitLock(LOCK_WAIT_MS);
  try {
    var store = PropertiesService.getScriptProperties();
    var daily = countDailyRequest(readJson(store, DAILY_COUNT_KEY), todayKey());
    store.setProperty(DAILY_COUNT_KEY, JSON.stringify(daily.next));
    if (!daily.ok) {
      return { ok: false, errors: daily.errors };
    }
    var checked = validateRecord(input);
    if (!checked.ok) {
      return { ok: false, errors: checked.errors };
    }
    var sheet = openSheet();
    var capacity = checkCapacity(sheet.getLastRow() - 1);
    if (!capacity.ok) {
      return { ok: false, errors: capacity.errors };
    }
    var fingerprint = recordFingerprint(checked.value);
    var duplicate = checkDuplicate(store.getProperty(LAST_FINGERPRINT_KEY), fingerprint);
    if (!duplicate.ok) {
      return { ok: false, errors: duplicate.errors };
    }
    sheet.appendRow(buildSafeRow(checked.value, new Date()));
    store.setProperty(LAST_FINGERPRINT_KEY, fingerprint);
    return { ok: true };
  } finally {
    lock.releaseLock();
  }
}

function todayKey() {
  return Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'yyyy-MM-dd');
}

function readJson(store, key) {
  try {
    return JSON.parse(store.getProperty(key) || 'null');
  } catch (error) {
    return null;
  }
}

function openSheet() {
  var book = SpreadsheetApp.getActiveSpreadsheet();
  // 새 시트는 미국 시간대로 만들어지므로 기록일시를 스크립트 시간대에 맞춘다.
  if (book.getSpreadsheetTimeZone() !== Session.getScriptTimeZone()) {
    book.setSpreadsheetTimeZone(Session.getScriptTimeZone());
  }
  var sheet = book.getSheetByName(SHEET_NAME) || book.insertSheet(SHEET_NAME);
  if (sheet.getLastRow() === 0) {
    sheet.appendRow(SHEET_HEADER);
  }
  return sheet;
}

function jsonOutput(payload) {
  return ContentService.createTextOutput(JSON.stringify(payload))
    .setMimeType(ContentService.MimeType.JSON);
}
