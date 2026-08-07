/**
 * Japanese UI shell for subpages (crypto/sp500/whitepaper/history).
 * Loaded with i18n-ja.js + i18n.js detection; applies if active lang is ja.
 */
(function () {
  "use strict";
  function apply() {
    if (!window.TOI_I18N_JA) return;
    if (window.TOI_I18N_ACTIVE !== "ja") return;
    var JA = window.TOI_I18N_JA;
    var back = document.querySelector("a.back");
    if (back) back.textContent = JA.common.back;

    // Generic title patterns by page path
    var path = (location.pathname || "").split("/").pop() || "";
    var map = {
      "crypto-latest.html": {
        title: "ビットコイン & イーサリアム — 最新のテクニカル・ファンダメンタル",
        h1: "ビットコイン & イーサリアム — 現在の視点",
      },
      "sp500-latest.html": {
        title: "S&P 500 — 最新のテクニカル・ファンダメンタル",
        h1: "S&P 500 — 現在の視点",
      },
      "tales-whitepaper.html": {
        title: "若き投資家の物語 — ホワイトペーパー / 全文",
        h1: null,
      },
      "crypto-whitepapers.html": {
        title: "ビットコイン & イーサリアム ホワイトペーパー",
        h1: "ビットコイン & イーサリアム ホワイトペーパー",
      },
      "wall-street-sp500-history.html": {
        title: "ウォール街とS&P 500の始まり",
        h1: "ウォール街とS&P 500の始まり",
      },
    };
    var conf = map[path];
    if (conf) {
      if (conf.title) document.title = conf.title + " | 若き投資家の物語";
      if (conf.h1) {
        var h1 = document.querySelector("h1");
        if (h1) h1.textContent = conf.h1;
      }
    }
    document.documentElement.lang = "ja";
    // Optional note under back link
    if (!document.getElementById("toi-ja-note") && path === "tales-whitepaper.html") {
      var note = document.createElement("p");
      note.id = "toi-ja-note";
      note.style.cssText = "max-width:40rem;margin:0.75rem auto 1rem;color:#9aabba;font-size:0.95rem;text-align:center;";
      note.textContent =
        "日本語の物語本文はホームページ（各章）でお読みいただけます。本ページは原文（英語）の全文記録です。";
      var toolbar = document.querySelector(".toolbar") || document.querySelector(".wrap");
      if (toolbar && toolbar.parentNode) toolbar.parentNode.insertBefore(note, toolbar.nextSibling);
    }
  }

  // Wait for i18n.js to set TOI_I18N_ACTIVE
  function wait() {
    if (window.TOI_I18N_ACTIVE) {
      apply();
      return;
    }
    var n = 0;
    var t = setInterval(function () {
      n++;
      if (window.TOI_I18N_ACTIVE || n > 40) {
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
