/**
 * Subpage chrome for ja / ko / es after i18n.js sets TOI_I18N_ACTIVE.
 */
(function () {
  "use strict";
  function apply() {
    var lang = window.TOI_I18N_ACTIVE;
    if (!lang || lang === "en") return;
    var D = window.TOI_I18N_STRINGS;
    if (!D) return;

    document.documentElement.lang = D.docLang || lang;
    var back = document.querySelector("a.back");
    if (back && D.common && D.common.back) back.textContent = D.common.back;

    var path = (location.pathname || "").split("/").pop() || "";
    var titles = {
      ja: {
        "crypto-latest.html": "ビットコイン & イーサリアム — 最新",
        "sp500-latest.html": "S&P 500 — 最新",
        "tales-whitepaper.html": "若き投資家の物語 — ホワイトペーパー",
        "crypto-whitepapers.html": "ビットコイン & イーサリアム ホワイトペーパー",
        "wall-street-sp500-history.html": "ウォール街とS&P 500の始まり",
      },
      ko: {
        "crypto-latest.html": "비트코인 & 이더리움 — 최신",
        "sp500-latest.html": "S&P 500 — 최신",
        "tales-whitepaper.html": "젊은 투자자의 이야기 — 백서",
        "crypto-whitepapers.html": "비트코인 & 이더리움 백서",
        "wall-street-sp500-history.html": "월스트리트와 S&P 500의 시작",
      },
      es: {
        "crypto-latest.html": "Bitcoin y Ethereum — actualidad",
        "sp500-latest.html": "S&P 500 — actualidad",
        "tales-whitepaper.html": "Relatos de un joven inversor — white paper",
        "crypto-whitepapers.html": "White papers de Bitcoin y Ethereum",
        "wall-street-sp500-history.html": "Wall Street y el origen del S&P 500",
      },
    };
    var map = titles[lang];
    if (map && map[path]) {
      document.title = map[path] + " | " + (D.brandTitle || "");
      var h1 = document.querySelector("h1");
      if (h1 && path !== "tales-whitepaper.html") h1.textContent = map[path];
    }

    if (path === "tales-whitepaper.html" && !document.getElementById("toi-loc-note")) {
      var notes = {
        ja: "日本語の物語本文はホームページ（各章）でお読みいただけます。本ページは原文（英語）の全文記録です。",
        ko: "한국어 이야기 본문은 홈페이지 각 장에서 읽을 수 있습니다. 이 페이지는 원문(영어) 전체 기록입니다.",
        es: "Puedes leer la historia en español en la página de inicio (capítulos). Esta página es el registro completo en inglés.",
      };
      if (notes[lang]) {
        var note = document.createElement("p");
        note.id = "toi-loc-note";
        note.style.cssText =
          "max-width:40rem;margin:0.75rem auto 1rem;color:#9aabba;font-size:0.95rem;text-align:center;";
        note.textContent = notes[lang];
        var toolbar = document.querySelector(".toolbar") || document.querySelector(".wrap");
        if (toolbar && toolbar.parentNode) {
          toolbar.parentNode.insertBefore(note, toolbar.nextSibling);
        }
      }
    }
  }

  function wait() {
    var n = 0;
    var t = setInterval(function () {
      n++;
      if (window.TOI_I18N_ACTIVE || n > 50) {
        clearInterval(t);
        apply();
      }
    }, 100);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", wait);
  } else {
    wait();
  }
})();
