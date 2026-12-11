// '틀리게 바꿔 보기': 문구 한 칸의 글자를 바꾼다(날짜 하루 밀기, 숫자 한 글자, 원자료의 다른 값).
// 글자만 바꾼다. 맞는지 틀린지는 정하지 않는다. 판정은 바꾼 문구를 Python 검사 함수가 한다.
(function (D) {
  "use strict";

  var DATE = /^(\d{4})-(\d{2})-(\d{2})$/;

  function nextDay(value) {
    var m = DATE.exec(value);
    if (!m) return null;
    var day = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3] + 1));
    return day.toISOString().slice(0, 10);
  }

  function bumpDigit(value) {
    var at = value.search(/\d(?=\D*$)/);
    if (at < 0) return null;
    return value.slice(0, at) + String((Number(value[at]) + 1) % 10) + value.slice(at + 1);
  }

  function swap(value, choices) {
    if (!choices || choices.length < 2) return null;
    var at = choices.indexOf(value);
    return choices[(at + 1) % choices.length];
  }

  // 바꾼 문구를 돌려준다. 칸을 나눌 수 없거나 바꿀 수 없으면 null.
  D.mutateText = function (text, mutation, candidates, separator) {
    var fields = text.split(separator);
    if (fields.length !== D.current().close.fieldLabels.length) return null;
    var value = fields[mutation.field];
    var changed = mutation.op === "nextDay" ? nextDay(value)
      : mutation.op === "bumpDigit" ? bumpDigit(value)
      : swap(value, candidates[String(mutation.field)]);
    if (changed === null || changed === value) return null;
    fields[mutation.field] = changed;
    return fields.join(separator);
  };
})(Demo);
