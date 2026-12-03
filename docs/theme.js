// AITY Weihnachtsbaum 2026 — Shared Light/Dark Theme Controller
(function () {
  var STORAGE_KEY = "aity_theme";
  var listeners = [];

  function getSystemTheme() {
    try {
      return window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches
        ? "light"
        : "dark";
    } catch (_) {
      return "dark";
    }
  }

  function getSavedTheme() {
    try {
      var saved = window.localStorage.getItem(STORAGE_KEY);
      if (saved === "light" || saved === "dark") return saved;
    } catch (_) {}
    return null;
  }

  function getCurrentTheme() {
    var attr = document.documentElement.getAttribute("data-theme");
    if (attr === "light" || attr === "dark") return attr;
    return getSavedTheme() || getSystemTheme();
  }

  function updateToggleButtons(theme) {
    var btns = document.querySelectorAll("#btn-theme-toggle, [data-theme-toggle]");
    var isLight = theme === "light";
    for (var i = 0; i < btns.length; i++) {
      var btn = btns[i];
      btn.setAttribute("aria-pressed", String(isLight));
      btn.setAttribute(
        "title",
        isLight ? "Zu Dark Mode wechseln" : "Zu Light Mode wechseln"
      );
      btn.setAttribute(
        "aria-label",
        isLight ? "Zu Dark Mode wechseln" : "Zu Light Mode wechseln"
      );
      var iconSun = btn.querySelector(".theme-icon-sun");
      var iconMoon = btn.querySelector(".theme-icon-moon");
      var textEl = btn.querySelector(".theme-toggle-text");
      if (iconSun) iconSun.hidden = !isLight;
      if (iconMoon) iconMoon.hidden = isLight;
      if (textEl) textEl.textContent = isLight ? "Hell" : "Dunkel";
    }
  }

  function applyTheme(theme, persist) {
    var normalized = theme === "light" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", normalized);
    document.documentElement.style.colorScheme = normalized;
    if (persist) {
      try {
        window.localStorage.setItem(STORAGE_KEY, normalized);
      } catch (_) {}
    }
    updateToggleButtons(normalized);
    for (var i = 0; i < listeners.length; i++) {
      try {
        listeners[i](normalized);
      } catch (_) {}
    }
    return normalized;
  }

  function toggleTheme() {
    return applyTheme(getCurrentTheme() === "light" ? "dark" : "light", true);
  }

  function initThemeControls() {
    var current = getCurrentTheme();
    applyTheme(current, false);

    var btns = document.querySelectorAll("#btn-theme-toggle, [data-theme-toggle]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].addEventListener("click", toggleTheme);
    }

    try {
      if (window.matchMedia) {
        var mq = window.matchMedia("(prefers-color-scheme: light)");
        var onSysChange = function (e) {
          if (!getSavedTheme()) {
            applyTheme(e.matches ? "light" : "dark", false);
          }
        };
        if (typeof mq.addEventListener === "function") {
          mq.addEventListener("change", onSysChange);
        }
      }
    } catch (_) {}
  }

  window.aityTheme = {
    get: getCurrentTheme,
    set: function (t) {
      return applyTheme(t, true);
    },
    toggle: toggleTheme,
    onChange: function (fn) {
      if (typeof fn === "function") listeners.push(fn);
    },
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initThemeControls);
  } else {
    initThemeControls();
  }
})();
