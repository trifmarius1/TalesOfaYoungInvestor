/**
 * Auto language: Japanese for visitors in Japan (geo-IP) or ja browser language.
 * Manual override via ?lang=ja|en or the language toggle (saved in localStorage).
 */
(function () {
  "use strict";
  var STORAGE_KEY = "toi_lang";
  var JA = window.TOI_I18N_JA || null;

  function qs(sel, root) {
    return (root || document).querySelector(sel);
  }
  function qsa(sel, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(sel));
  }

  function getParamLang() {
    try {
      var u = new URL(window.location.href);
      var l = (u.searchParams.get("lang") || "").toLowerCase();
      if (l === "ja" || l === "jp") return "ja";
      if (l === "en") return "en";
    } catch (e) {}
    return null;
  }

  function getStoredLang() {
    try {
      var s = localStorage.getItem(STORAGE_KEY);
      if (s === "ja" || s === "en") return s;
    } catch (e) {}
    return null;
  }

  function setStoredLang(lang) {
    try {
      localStorage.setItem(STORAGE_KEY, lang);
    } catch (e) {}
  }

  function browserPrefersJapanese() {
    var list = [];
    if (navigator.languages && navigator.languages.length) {
      list = navigator.languages;
    } else if (navigator.language) {
      list = [navigator.language];
    }
    for (var i = 0; i < list.length; i++) {
      var l = String(list[i] || "").toLowerCase();
      if (l === "ja" || l.indexOf("ja-") === 0) return true;
    }
    return false;
  }

  /** Geo-IP: Japan → Japanese. Fail open to browser / English. */
  function detectCountryJapan() {
    var controllers = [];
    function get(url, parse) {
      var ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
      if (ctrl) controllers.push(ctrl);
      var timer = setTimeout(function () {
        if (ctrl) ctrl.abort();
      }, 3500);
      return fetch(url, {
        method: "GET",
        credentials: "omit",
        mode: "cors",
        signal: ctrl ? ctrl.signal : undefined,
      })
        .then(function (r) {
          if (!r.ok) throw new Error("geo http");
          return r.json();
        })
        .then(function (j) {
          clearTimeout(timer);
          return parse(j);
        })
        .catch(function () {
          clearTimeout(timer);
          return null;
        });
    }

    // Multiple free HTTPS endpoints (CORS-friendly where possible)
    return Promise.race([
      get("https://get.geojs.io/v1/ip/country.json", function (j) {
        return j && (j.country === "JP" || j.country === "jp") ? "JP" : j && j.country ? String(j.country).toUpperCase() : null;
      }),
      get("https://ipapi.co/json/", function (j) {
        return j && j.country_code ? String(j.country_code).toUpperCase() : null;
      }),
      get("https://ipwho.is/", function (j) {
        return j && j.success !== false && j.country_code
          ? String(j.country_code).toUpperCase()
          : null;
      }),
      new Promise(function (resolve) {
        setTimeout(function () {
          resolve(null);
        }, 3600);
      }),
    ]).then(function (cc) {
      return cc === "JP";
    });
  }

  function setText(el, text) {
    if (!el || text == null) return;
    el.textContent = text;
  }

  function setHtml(el, html) {
    if (!el || html == null) return;
    el.innerHTML = html;
  }

  function applyJapanese() {
    if (!JA) return;
    document.documentElement.lang = "ja";
    document.documentElement.setAttribute("data-toi-lang", "ja");

    if (JA.meta) {
      if (JA.meta.title) document.title = JA.meta.title;
      var md = qs('meta[name="description"]');
      if (md && JA.meta.description) md.setAttribute("content", JA.meta.description);
    }

    setText(qs(".brand-title"), JA.brandTitle);
    setText(qs(".brand-tag"), JA.brandTag);

    var navMap = [
      ["#beginning", JA.nav.beginning],
      ["#lessons", JA.nav.lessons],
      ["#exit", JA.nav.exit],
      ["#crypto", JA.nav.crypto],
      ["#chapter-5", JA.nav.traditional],
      ["#chapter-6", JA.nav.takeaways],
      ["#memory", JA.nav.memory],
      ["#donations", JA.nav.donate],
    ];
    navMap.forEach(function (pair) {
      var a = qs('nav a[href="' + pair[0] + '"]');
      setText(a, pair[1]);
    });

    qsa(".live-dot").forEach(function (el) {
      el.setAttribute("title", JA.live);
    });
    qsa(".chart-hint").forEach(function (el) {
      setText(el, JA.chartHint);
    });
    setText(qs("#price-status"), JA.loadingPrices);
    var spySrc = qs("#spy-source");
    if (spySrc && /Loading|読み込み/.test(spySrc.textContent || "")) {
      setText(spySrc, JA.loading);
    }

    setText(qs("#chart-modal-title"), JA.chart.title);
    setText(qs("#chart-modal-sub"), JA.chart.sub);
    var labels = qsa(".chart-stat .label");
    if (labels[0]) setText(labels[0], JA.chart.start);
    if (labels[1]) setText(labels[1], JA.chart.ath);
    if (labels[2]) setText(labels[2], JA.chart.current);
    if (labels[3]) setText(labels[3], JA.chart.change);
    setText(qs("#chart-loading"), JA.chart.loading);
    setText(qs("#chart-source-note"), JA.chart.source);
    setText(qs("#chart-replay"), JA.chart.replay);
    var closeBtn = qs(".chart-close");
    if (closeBtn) closeBtn.setAttribute("aria-label", JA.chart.close);

    setText(qs(".hero-eyebrow"), JA.hero.eyebrow);
    var heroTitle = qs(".hero h1 a");
    setText(heroTitle, JA.brandTitle);
    var deds = qsa(".hero .dedication");
    if (deds[0]) setText(deds[0], JA.hero.dedication);
    if (deds[1]) setText(deds[1], JA.hero.dedicationSub);
    setText(qs(".hero .purpose"), JA.hero.purpose);

    var hubTitles = qsa(".info-hub .hub-title");
    var hubDescs = qsa(".info-hub .hub-desc");
    var hubCtas = qsa(".info-hub .hub-cta");
    if (hubTitles[0]) setText(hubTitles[0], JA.hubs.cryptoTitle);
    if (hubDescs[0]) setText(hubDescs[0], JA.hubs.cryptoDesc);
    if (hubCtas[0]) setText(hubCtas[0], JA.hubs.cryptoCta);
    if (hubTitles[1]) setText(hubTitles[1], JA.hubs.spxTitle);
    if (hubDescs[1]) setText(hubDescs[1], JA.hubs.spxDesc);
    if (hubCtas[1]) setText(hubCtas[1], JA.hubs.spxCta);

    var picTitles = qsa(".side-art-mobile .pic-label-title, .side-art .pic-label-title");
    var picSubs = qsa(".side-art-mobile .pic-label-sub, .side-art .pic-label-sub");
    // desktop left/right + mobile: order crypto, wall, crypto, wall if both present
    if (picTitles[0]) setText(picTitles[0], JA.side.cryptoTitle);
    if (picSubs[0]) setText(picSubs[0], JA.side.cryptoSub);
    if (picTitles[1]) setText(picTitles[1], JA.side.wallTitle);
    if (picSubs[1]) setText(picSubs[1], JA.side.wallSub);
    if (picTitles[2]) setText(picTitles[2], JA.side.cryptoTitle);
    if (picSubs[2]) setText(picSubs[2], JA.side.cryptoSub);
    if (picTitles[3]) setText(picTitles[3], JA.side.wallTitle);
    if (picSubs[3]) setText(picSubs[3], JA.side.wallSub);

    var C = JA.chapters;
    function fillChapter(id, num, title, paragraphs) {
      var art = qs("#" + id);
      if (!art) return;
      var sn = qs(".section-number", art);
      var h2 = qs("h2", art);
      var ps = qsa("p", art).filter(function (p) {
        return !p.classList.contains("section-number");
      });
      setText(sn, num);
      setText(h2, title);
      paragraphs.forEach(function (t, i) {
        if (ps[i]) setText(ps[i], t);
      });
    }
    fillChapter("beginning", C.c1num, C.c1title, [C.c1p1, C.c1p2]);
    fillChapter("lessons", C.c2num, C.c2title, [C.c2p1, C.c2p2, C.c2p3]);
    fillChapter("exit", C.c3num, C.c3title, [C.c3p1]);
    fillChapter("crypto", C.c4num, C.c4title, [C.c4p1, C.c4p2, C.c4p3]);
    fillChapter("chapter-5", C.c5num, C.c5title, [C.c5p1, C.c5p2]);
    fillChapter("chapter-6", C.c6num, C.c6title, [C.c6p1]);

    var mem = qs("#memory");
    if (mem) {
      setText(qs("h2", mem), JA.memory.title);
      setText(qs("p.love", mem), JA.memory.love);
      var bq = qs("blockquote", mem);
      if (bq) {
        var mark = qs(".quote-mark", bq);
        bq.textContent = "";
        if (mark) {
          bq.appendChild(mark);
          bq.appendChild(document.createTextNode(JA.memory.quote));
        } else {
          bq.textContent = JA.memory.quote;
        }
      }
    }

    var aud = qs("#audience");
    if (aud) {
      setText(qs("h2", aud), JA.audience.title);
      var ap = qs("p", aud);
      if (ap) setHtml(ap, JA.audience.body);
    }

    var don = qs("#donations");
    if (don && JA.donations) {
      setText(qs("h2", don), JA.donations.title);
      setHtml(qs(".donations-lead", don), JA.donations.lead);
      var lab = qs("label[for='btc-donation-address']", don);
      setText(lab, JA.donations.label);
      setText(qs("#btc-copy-btn"), JA.donations.copy);
      var net = qs(".donations-wallet p[style]", don);
      if (net) setText(net, JA.donations.network);
      setHtml(qs(".donations-thanks", don), JA.donations.thanks);
      var dps = qsa(".donations-disclaimer p", don);
      if (dps[0]) setHtml(dps[0], JA.donations.d1);
      if (dps[1]) setHtml(dps[1], JA.donations.d2);
      if (dps[2]) setHtml(dps[2], JA.donations.d3);
    }

    var disc = qs("#disclaimer");
    if (disc) {
      setText(qs("h2", disc), JA.disclaimer.title);
      var dpars = qsa("p", disc);
      if (dpars[0]) setText(dpars[0], JA.disclaimer.p1);
      if (dpars[1]) setText(dpars[1], JA.disclaimer.p2);
      if (dpars[2]) setText(dpars[2], JA.disclaimer.p3);
      setText(qs(".risk-note", disc), JA.disclaimer.risk);
    }

    var footPs = qsa("footer p");
    // 0 title, 1 edu, 2 memory, 3 support, 4 sitemap links
    if (footPs[1]) setText(footPs[1], JA.footer.edu);
    if (footPs[2]) setText(footPs[2], JA.footer.memory);
    if (footPs[3]) {
      var sa = qs("a", footPs[3]);
      if (sa) {
        setText(sa, JA.footer.support);
        footPs[3].innerHTML = "";
        footPs[3].appendChild(sa);
        footPs[3].appendChild(document.createTextNode(" " + JA.footer.eduOnly));
      }
    }
    var sm = qs('footer a[href="sitemap.html"]');
    if (sm) setText(sm, JA.footer.sitemap);

    setText(qs("#chat-fab"), JA.chat.fab);
    setText(qs("#chat-panel-title"), JA.chat.title);
    setText(qs(".chat-lead"), JA.chat.lead);
    setText(qs(".chat-note"), JA.chat.note);
    var tawkBtn = qs(".chat-action.tawk-btn");
    if (tawkBtn) setText(tawkBtn, JA.chat.open);
    var chatClose = qs("#chat-close");
    if (chatClose) chatClose.setAttribute("aria-label", JA.chat.close);

    // Patch dynamic English strings that scripts may inject later
    window.TOI_I18N_ACTIVE = "ja";
    window.TOI_I18N_STRINGS = JA;
  }

  function ensureLangToggle(current) {
    if (qs("#toi-lang-switch")) return;
    var bar = document.createElement("div");
    bar.id = "toi-lang-switch";
    bar.setAttribute("role", "navigation");
    bar.setAttribute("aria-label", "Language");
    bar.innerHTML =
      '<button type="button" data-lang="en" class="toi-lang-btn">English</button>' +
      '<span class="toi-lang-sep" aria-hidden="true">|</span>' +
      '<button type="button" data-lang="ja" class="toi-lang-btn">日本語</button>';
    document.body.appendChild(bar);
    qsa(".toi-lang-btn", bar).forEach(function (btn) {
      btn.classList.toggle("active", btn.getAttribute("data-lang") === current);
      btn.addEventListener("click", function () {
        var lang = btn.getAttribute("data-lang");
        setStoredLang(lang);
        // Reload to restore English cleanly from HTML source
        var u = new URL(window.location.href);
        u.searchParams.set("lang", lang);
        window.location.href = u.toString();
      });
    });
  }

  function injectToggleStyles() {
    if (qs("#toi-lang-style")) return;
    var s = document.createElement("style");
    s.id = "toi-lang-style";
    s.textContent =
      "#toi-lang-switch{position:fixed;left:max(0.6rem,env(safe-area-inset-left));bottom:max(0.75rem,env(safe-area-inset-bottom));z-index:10045;" +
      "display:flex;align-items:center;gap:0.35rem;padding:0.4rem 0.65rem;border-radius:999px;" +
      "background:rgba(12,22,32,0.92);border:1px solid rgba(212,175,55,0.4);box-shadow:0 8px 24px rgba(0,0,0,0.4);font-size:0.8rem;}" +
      "#toi-lang-switch .toi-lang-btn{background:none;border:none;color:#9aabba;font:inherit;font-weight:700;cursor:pointer;padding:0.2rem 0.35rem;}" +
      "#toi-lang-switch .toi-lang-btn.active{color:#e8d48b;}" +
      "#toi-lang-switch .toi-lang-sep{color:#5a6a78;}" +
      "@media (max-width:1279px){#toi-lang-switch{bottom:max(4.2rem,calc(env(safe-area-inset-bottom) + 3.4rem));}}";
    document.head.appendChild(s);
  }

  function resolveLang() {
    var param = getParamLang();
    if (param) {
      setStoredLang(param);
      return Promise.resolve(param);
    }
    var stored = getStoredLang();
    if (stored) return Promise.resolve(stored);

    // Auto: Japanese IP (primary) or Japanese browser language → ja
    return detectCountryJapan().then(function (isJp) {
      if (isJp) return "ja";
      if (browserPrefersJapanese()) return "ja";
      return "en";
    });
  }

  function boot() {
    if (!JA) {
      injectToggleStyles();
      ensureLangToggle("en");
      return;
    }
    resolveLang().then(function (lang) {
      injectToggleStyles();
      ensureLangToggle(lang);
      if (lang === "ja") {
        applyJapanese();
      } else {
        document.documentElement.setAttribute("data-toi-lang", "en");
        window.TOI_I18N_ACTIVE = "en";
      }
    });
  }

  // Expose for copy-button status messages etc.
  window.TOI_i18n = {
    t: function (path) {
      if (window.TOI_I18N_ACTIVE !== "ja" || !JA) return null;
      var parts = path.split(".");
      var cur = JA;
      for (var i = 0; i < parts.length; i++) {
        if (!cur || cur[parts[i]] == null) return null;
        cur = cur[parts[i]];
      }
      return cur;
    },
    getLang: function () {
      return window.TOI_I18N_ACTIVE || "en";
    },
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
