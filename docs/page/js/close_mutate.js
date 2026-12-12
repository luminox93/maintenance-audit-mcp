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

  // 바꾸지 못한 까닭(바꿀 방법별). 판정이 아니라 글자를 고치지 못한 사정만 적는다.
  var CANNOT = {
    nextDay: "YYYY-MM-DD 꼴이 아니라 하루 밀 수 없다",
    bumpDigit: "숫자가 없어 바꿀 글자가 없다",
    swap: "바꿔 넣을 다른 값이 없다"
  };

  // 구분 기호 꼴이 약속(separator, 빈칸 하나 + 막대 + 빈칸 하나)과 다른가. 안내 글을 붙일지만 정한다.
  D.oddSeparator = function (text, separator) {
    var bar = separator.trim();
    if (text.indexOf(bar) < 0) return true;
    return text.split(bar).length !== text.split(separator).length || text.indexOf(" " + separator) >= 0 ||
      text.indexOf(separator + " ") >= 0;
  };

  // 바꾼 문구를 { text }로, 바꾸지 못하면 { reason }(한 줄 까닭)으로 돌려준다.
  D.mutateText = function (text, mutation, candidates, separator) {
    var labels = D.current().close.fieldLabels;
    var fields = text.split(separator);
    if (fields.length !== labels.length) {
      return { reason: "문구가 “" + separator + "”로 나눈 " + labels.length + "칸이 아니라(지금 " + fields.length +
        "칸) 바꿀 칸을 찾지 못했다." };
    }
    var value = fields[mutation.field];
    var changed = mutation.op === "nextDay" ? nextDay(value)
      : mutation.op === "bumpDigit" ? bumpDigit(value)
      : swap(value, candidates[String(mutation.field)]);
    if (changed === null || changed === value) {
      return { reason: labels[mutation.field] + " 칸 “" + value + "”은 " + CANNOT[mutation.op] + "." };
    }
    fields[mutation.field] = changed;
    return { text: fields.join(separator) };
  };
})(Demo);
