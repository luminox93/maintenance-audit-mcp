// 구글 시트에 한 줄 더하는 웹 앱. 순수 함수는 logic.js에 있다.
var SHEET_ID_PLACEHOLDER = '<시트 ID를 여기에 적는다>';
var SHEET_NAME = '기록';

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

function appendRecord(input) {
  var checked = validateRecord(input);
  if (!checked.ok) {
    return { ok: false, errors: checked.errors };
  }
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    var sheet = openSheet();
    sheet.appendRow(buildSafeRow(checked.value, new Date()));
    return { ok: true };
  } finally {
    lock.releaseLock();
  }
}

function openSheet() {
  var book = SpreadsheetApp.openById(SHEET_ID_PLACEHOLDER);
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
