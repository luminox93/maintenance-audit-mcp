// 탭: 해 볼 것 일곱 가지. 방향키·Home·End로 옮기고, 주소의 #이름으로 바로 열 수 있다.
(function (D) {
  "use strict";

  var listeners = [];

  function tabs() { return Array.prototype.slice.call(document.querySelectorAll('[role="tab"]')); }

  D.currentTab = function () {
    var on = document.querySelector('[role="tab"][aria-selected="true"]');
    return on ? on.getAttribute("data-tab") : null;
  };

  D.onTab = function (fn) { listeners.push(fn); };

  D.selectTab = function (name, focus) {
    tabs().forEach(function (tab) {
      var on = tab.getAttribute("data-tab") === name;
      tab.setAttribute("aria-selected", on ? "true" : "false");
      tab.tabIndex = on ? 0 : -1;
      D.byId(tab.getAttribute("aria-controls")).hidden = !on;
      if (on && focus) tab.focus();
    });
    if (history.replaceState) history.replaceState(null, "", "#" + name);
    listeners.forEach(function (fn) { fn(name); });
  };

  function onKey(event) {
    var list = tabs();
    var at = list.indexOf(event.target);
    var next = { ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: list.length - 1 }[event.key];
    if (next === undefined) return;
    event.preventDefault();
    next = (next + list.length) % list.length;
    D.selectTab(list[next].getAttribute("data-tab"), true);
  }

  D.initTabs = function () {
    tabs().forEach(function (tab) {
      tab.addEventListener("click", function () { D.selectTab(tab.getAttribute("data-tab"), false); });
      tab.addEventListener("keydown", onKey);
    });
    var wanted = (location.hash || "").replace("#", "");
    var known = tabs().some(function (tab) { return tab.getAttribute("data-tab") === wanted; });
    D.selectTab(known ? wanted : "close", false);
  };
})(Demo);
