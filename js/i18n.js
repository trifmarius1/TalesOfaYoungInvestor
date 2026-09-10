/**
 * Multi-language engine for Tales of a Young Investor
 * ja = Japan IP / browser ja
 * ko = South Korea IP / browser ko
 * es = Spanish-speaking Americas IP / browser es
 * de = Germany / Austria / Liechtenstein IP / browser de
 * fr = France / Monaco IP / browser fr
 * ro = Romania / Moldova IP / browser ro
 * en = default
 *
 * Force language: ?lang=en|ja|ko|es|de|fr|ro  (always wins over localStorage)
 * Toggle: EN | JA | KO | ES | DE | FR | RO
 */
(function () {
  "use strict";
  var STORAGE_KEY = "toi_lang";
  var STORAGE_VER_KEY = "toi_lang_ver";
  var STORAGE_VER = "7"; // bump clears stale prefs when languages are added
  var SUPPORTED = { en: true, ja: true, ko: true, es: true, de: true, fr: true, ro: true };
  var LANG_BUTTONS = [
    { id: "en", label: "EN" },
    { id: "ja", label: "JA" },
    { id: "ko", label: "KO" },
    { id: "es", label: "ES" },
    { id: "de", label: "DE" },
    { id: "fr", label: "FR" },
    { id: "ro", label: "RO" },
  ];

  // One-time clear of old language prefs (e.g. stuck "ja" from earlier tests)
  try {
    if (localStorage.getItem(STORAGE_VER_KEY) !== STORAGE_VER) {
      localStorage.removeItem(STORAGE_KEY);
      localStorage.setItem(STORAGE_VER_KEY, STORAGE_VER);
    }
  } catch (e) {}

  var ES_AMERICAS = {
    AR: 1, BO: 1, CL: 1, CO: 1, CR: 1, CU: 1, DO: 1, EC: 1, SV: 1,
    GT: 1, HN: 1, MX: 1, NI: 1, PA: 1, PY: 1, PE: 1, PR: 1, UY: 1, VE: 1,
  };
  var DE_COUNTRIES = { DE: 1, AT: 1, LI: 1 };
  var FR_COUNTRIES = { FR: 1, MC: 1 };
  var RO_COUNTRIES = { RO: 1, MD: 1 };

  function qs(sel, root) {
    return (root || document).querySelector(sel);
  }
  function qsa(sel, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(sel));
  }

  function dictFor(lang) {
    // Strict: never fall back to another language's dictionary
    if (lang === "ja") return window.TOI_I18N_JA || null;
    if (lang === "ko") return window.TOI_I18N_KO || null;
    if (lang === "es") return window.TOI_I18N_ES || null;
    if (lang === "de") return window.TOI_I18N_DE || null;
    if (lang === "fr") return window.TOI_I18N_FR || null;
    if (lang === "ro") return window.TOI_I18N_RO || null;
    return null;
  }

  function normalizeLang(raw) {
    var l = String(raw || "").toLowerCase().trim();
    if (l === "jp" || l === "jpn") return "ja";
    if (l === "kr" || l === "kor") return "ko";
    if (l === "spa" || l === "esp") return "es";
    if (l === "deu" || l === "ger") return "de";
    if (l === "fra" || l === "fre") return "fr";
    if (l === "ron" || l === "rum") return "ro";
    if (SUPPORTED[l]) return l;
    return null;
  }

  function getParamLang() {
    try {
      var u = new URL(window.location.href);
      return normalizeLang(u.searchParams.get("lang"));
    } catch (e) {
      return null;
    }
  }

  function getStoredLang() {
    try {
      return normalizeLang(localStorage.getItem(STORAGE_KEY));
    } catch (e) {
      return null;
    }
  }

  function setStoredLang(lang) {
    try {
      if (SUPPORTED[lang]) localStorage.setItem(STORAGE_KEY, lang);
    } catch (e) {}
  }

  function browserLangHints() {
    var list = [];
    try {
      if (navigator.languages && navigator.languages.length) list = navigator.languages.slice();
      else if (navigator.language) list = [navigator.language];
    } catch (e) {}
    var out = { ja: false, ko: false, es: false, de: false, fr: false, ro: false };
    for (var i = 0; i < list.length; i++) {
      var l = String(list[i] || "").toLowerCase();
      if (l === "ja" || l.indexOf("ja-") === 0) out.ja = true;
      if (l === "ko" || l.indexOf("ko-") === 0) out.ko = true;
      if (l === "es" || l.indexOf("es-") === 0) out.es = true;
      if (l === "de" || l.indexOf("de-") === 0) out.de = true;
      if (l === "fr" || l.indexOf("fr-") === 0) out.fr = true;
      if (l === "ro" || l.indexOf("ro-") === 0) out.ro = true;
    }
    return out;
  }

  function detectCountryCode() {
    var GEO_HOSTS = { "get.geojs.io": 1, "ipapi.co": 1, "ipwho.is": 1 };
    function get(url, parse) {
      try {
        var u = new URL(url);
        if (u.protocol !== "https:" || !GEO_HOSTS[u.hostname]) {
          return Promise.resolve(null);
        }
      } catch (e) {
        return Promise.resolve(null);
      }
      var ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
      var done = false;
      var timer = setTimeout(function () {
        if (ctrl && !done) ctrl.abort();
      }, 4000);
      return fetch(url, {
        method: "GET",
        credentials: "omit",
        mode: "cors",
        cache: "no-store",
        signal: ctrl ? ctrl.signal : undefined,
      })
        .then(function (r) {
          if (!r.ok) throw new Error("geo");
          return r.json();
        })
        .then(function (j) {
          done = true;
          clearTimeout(timer);
          var cc = parse(j);
          cc = cc ? String(cc).toUpperCase() : "";
          return /^[A-Z]{2}$/.test(cc) ? cc : null;
        })
        .catch(function () {
          done = true;
          clearTimeout(timer);
          return null;
        });
    }

    // Prefer first *successful non-null* country (not first settled null)
    return Promise.all([
      get("https://get.geojs.io/v1/ip/country.json", function (j) {
        return j && j.country ? j.country : null;
      }),
      get("https://ipapi.co/json/", function (j) {
        return j && j.country_code ? j.country_code : null;
      }),
      get("https://ipwho.is/", function (j) {
        return j && j.success !== false && j.country_code ? j.country_code : null;
      }),
    ]).then(function (codes) {
      for (var i = 0; i < codes.length; i++) {
        if (codes[i]) return codes[i];
      }
      return null;
    });
  }

  function setText(el, text) {
    if (!el || text == null) return;
    el.textContent = text;
  }
  var RICH_TAGS = { STRONG: 1, EM: 1, SPAN: 1 };
  function setHtml(el, html) {
    if (!el || html == null) return;
    var frag = document.createDocumentFragment();
    try {
      var parsed = new DOMParser().parseFromString(
        "<div>" + String(html) + "</div>",
        "text/html"
      );
      var root = parsed.body && parsed.body.firstChild;
      function copy(src, dst) {
        if (!src) return;
        var kids = src.childNodes;
        for (var i = 0; i < kids.length; i++) {
          var n = kids[i];
          if (n.nodeType === 3) {
            dst.appendChild(document.createTextNode(n.nodeValue));
          } else if (n.nodeType === 1 && RICH_TAGS[n.tagName]) {
            var tag = n.tagName.toLowerCase();
            var e = document.createElement(tag);
            if (tag === "span" && n.getAttribute("class") === "label") {
              e.className = "label";
            }
            copy(n, e);
            dst.appendChild(e);
          } else if (n.nodeType === 1) {
            copy(n, dst);
          }
        }
      }
      copy(root, frag);
    } catch (err) {
      el.textContent = String(html).replace(/<[^>]+>/g, "");
      return;
    }
    while (el.firstChild) el.removeChild(el.firstChild);
    el.appendChild(frag);
  }

  function applyDict(D, lang) {
    if (!D || !lang || lang === "en") return false;

    // Safety: refuse wrong pack (prevents Japanese showing for ko/es)
    var brand = D.brandTitle || "";
    if (lang === "ko" && !/[\uAC00-\uD7A3]/.test(brand)) return false;
    if (lang === "ja" && !/[\u3040-\u30ff\u4e00-\u9faf]/.test(brand)) return false;
    if (lang === "es" && !/[áéíóúñÁÉÍÓÚÑ]/.test(brand) && brand.indexOf("Relatos") === -1) {
      // Spanish brand uses "Relatos" without special chars required
      if (brand.indexOf("Relatos") === -1 && brand.indexOf("inversor") === -1) return false;
    }
    if (lang === "de" && brand.indexOf("Geschichten") === -1) return false;
    if (lang === "fr" && brand.indexOf("jeune") === -1 && brand.indexOf("Récits") === -1) {
      return false;
    }
    if (lang === "ro" && brand.indexOf("tânăr") === -1 && brand.indexOf("Pove") === -1) {
      return false;
    }

    document.documentElement.lang = D.docLang || lang;
    document.documentElement.setAttribute("data-toi-lang", lang);

    if (D.meta) {
      // Home only: subpages keep their own title, then i18n-page.js localizes it
      var isHome = !!qs(".brand-title") && !!qs(".hero");
      if (isHome && D.meta.title) document.title = D.meta.title;
      var md = qs('meta[name="description"]');
      if (md && D.meta.description) md.setAttribute("content", D.meta.description);
    }

    setText(qs(".brand-title"), D.brandTitle);
    setText(qs(".brand-tag"), D.brandTag);

    [
      ["#beginning", D.nav.beginning],
      ["#lessons", D.nav.lessons],
      ["#exit", D.nav.exit],
      ["#crypto", D.nav.crypto],
      ["#chapter-5", D.nav.traditional],
      ["#chapter-6", D.nav.takeaways],
      ["#memory", D.nav.memory],
      ["#donations", D.nav.donate],
    ].forEach(function (pair) {
      setText(qs('nav a[href="' + pair[0] + '"]'), pair[1]);
    });

    qsa(".live-dot").forEach(function (el) {
      el.setAttribute("title", D.live);
    });
    qsa(".chart-hint").forEach(function (el) {
      setText(el, D.chartHint);
    });
    setText(qs("#price-status"), D.loadingPrices);
    var spySrc = qs("#spy-source");
    if (spySrc) setText(spySrc, D.loading);

    if (D.chart) {
      setText(qs("#chart-modal-title"), D.chart.title);
      setText(qs("#chart-modal-sub"), D.chart.sub);
      var labels = qsa(".chart-stat .label");
      if (labels[0]) setText(labels[0], D.chart.start);
      if (labels[1]) setText(labels[1], D.chart.ath);
      if (labels[2]) setText(labels[2], D.chart.current);
      if (labels[3]) setText(labels[3], D.chart.change);
      setText(qs("#chart-loading"), D.chart.loading);
      setText(qs("#chart-source-note"), D.chart.source);
      setText(qs("#chart-replay"), D.chart.replay);
      var closeBtn = qs(".chart-close");
      if (closeBtn) closeBtn.setAttribute("aria-label", D.chart.close);
    }

    setText(qs(".hero-eyebrow"), D.hero.eyebrow);
    setText(qs(".hero h1 a"), D.brandTitle);
    var deds = qsa(".hero .dedication");
    if (deds[0]) setText(deds[0], D.hero.dedication);
    if (deds[1]) setText(deds[1], D.hero.dedicationSub);
    setText(qs(".hero .purpose"), D.hero.purpose);

    var hubTitles = qsa(".info-hub .hub-title");
    var hubDescs = qsa(".info-hub .hub-desc");
    var hubCtas = qsa(".info-hub .hub-cta");
    if (hubTitles[0]) setText(hubTitles[0], D.hubs.cryptoTitle);
    if (hubDescs[0]) setText(hubDescs[0], D.hubs.cryptoDesc);
    if (hubCtas[0]) setText(hubCtas[0], D.hubs.cryptoCta);
    if (hubTitles[1]) setText(hubTitles[1], D.hubs.spxTitle);
    if (hubDescs[1]) setText(hubDescs[1], D.hubs.spxDesc);
    if (hubCtas[1]) setText(hubCtas[1], D.hubs.spxCta);

    var picTitles = qsa(".side-art-mobile .pic-label-title, .side-art .pic-label-title");
    var picSubs = qsa(".side-art-mobile .pic-label-sub, .side-art .pic-label-sub");
    var pairs = [
      [D.side.cryptoTitle, D.side.cryptoSub],
      [D.side.wallTitle, D.side.wallSub],
      [D.side.cryptoTitle, D.side.cryptoSub],
      [D.side.wallTitle, D.side.wallSub],
    ];
    for (var pi = 0; pi < pairs.length; pi++) {
      if (picTitles[pi]) setText(picTitles[pi], pairs[pi][0]);
      if (picSubs[pi]) setText(picSubs[pi], pairs[pi][1]);
    }

    var C = D.chapters;
    function fillChapter(id, num, title, paragraphs) {
      var art = qs("#" + id);
      if (!art) return;
      setText(qs(".section-number", art), num);
      setText(qs("h2", art), title);
      var ps = qsa("p", art).filter(function (p) {
        return !p.classList.contains("section-number");
      });
      for (var i = 0; i < paragraphs.length; i++) {
        if (ps[i]) setText(ps[i], paragraphs[i]);
      }
    }
    fillChapter("beginning", C.c1num, C.c1title, [C.c1p1, C.c1p2]);
    fillChapter("lessons", C.c2num, C.c2title, [C.c2p1, C.c2p2, C.c2p3]);
    fillChapter("exit", C.c3num, C.c3title, [C.c3p1]);
    fillChapter("crypto", C.c4num, C.c4title, [C.c4p1, C.c4p2, C.c4p3]);
    fillChapter("chapter-5", C.c5num, C.c5title, [C.c5p1, C.c5p2]);
    fillChapter("chapter-6", C.c6num, C.c6title, [C.c6p1]);

    var mem = qs("#memory");
    if (mem && D.memory) {
      setText(qs("h2", mem), D.memory.title);
      setText(qs("p.love", mem), D.memory.love);
      var bq = qs("blockquote", mem);
      if (bq) {
        var mark = qs(".quote-mark", bq);
        bq.textContent = "";
        if (mark) {
          bq.appendChild(mark);
          bq.appendChild(document.createTextNode(D.memory.quote));
        } else {
          bq.textContent = D.memory.quote;
        }
      }
    }

    var aud = qs("#audience");
    if (aud && D.audience) {
      setText(qs("h2", aud), D.audience.title);
      var ap = qs("p", aud);
      if (ap) setHtml(ap, D.audience.body);
    }

    var don = qs("#donations");
    if (don && D.donations) {
      setText(qs("h2", don), D.donations.title);
      setHtml(qs(".donations-lead", don), D.donations.lead);
      setText(qs("label[for='btc-donation-address']", don), D.donations.label);
      setText(qs("#btc-copy-btn"), D.donations.copy);
      var net = qs(".donations-wallet p[style]", don);
      if (net) setText(net, D.donations.network);
      setHtml(qs(".donations-thanks", don), D.donations.thanks);
      var dps = qsa(".donations-disclaimer p", don);
      if (dps[0]) setHtml(dps[0], D.donations.d1);
      if (dps[1]) setHtml(dps[1], D.donations.d2);
      if (dps[2]) setHtml(dps[2], D.donations.d3);
    }

    var disc = qs("#disclaimer");
    if (disc && D.disclaimer) {
      setText(qs("h2", disc), D.disclaimer.title);
      var dpars = qsa("p", disc);
      if (dpars[0]) setText(dpars[0], D.disclaimer.p1);
      if (dpars[1]) setText(dpars[1], D.disclaimer.p2);
      if (dpars[2]) setText(dpars[2], D.disclaimer.p3);
      setText(qs(".risk-note", disc), D.disclaimer.risk);
    }

    var footPs = qsa("footer p");
    if (footPs[1]) setText(footPs[1], D.footer.edu);
    if (footPs[2]) setText(footPs[2], D.footer.memory);
    if (footPs[3]) {
      var sa = qs("a", footPs[3]);
      if (sa) {
        setText(sa, D.footer.support);
        while (footPs[3].firstChild) footPs[3].removeChild(footPs[3].firstChild);
        footPs[3].appendChild(sa);
        footPs[3].appendChild(document.createTextNode(" " + D.footer.eduOnly));
      }
    }
    var sm = qs('footer a[href="sitemap.html"]');
    if (sm) setText(sm, D.footer.sitemap);

    if (D.chat) {
      setText(qs("#chat-fab"), D.chat.fab);
      setText(qs("#chat-panel-title"), D.chat.title);
      setText(qs(".chat-lead"), D.chat.lead);
      setText(qs(".chat-note"), D.chat.note);
      var tawkBtn = qs(".chat-action.tawk-btn");
      if (tawkBtn) setText(tawkBtn, D.chat.open);
      var tawkWin = qs(".chat-action.tawk-win");
      if (tawkWin && D.chat.openWindow) setText(tawkWin, D.chat.openWindow);
      var chatClose = qs("#chat-close");
      if (chatClose) chatClose.setAttribute("aria-label", D.chat.close);
    }

    window.TOI_I18N_ACTIVE = lang;
    window.TOI_I18N_STRINGS = D;
    try {
      document.dispatchEvent(new Event("toi-i18n-ready"));
    } catch (e) {}
    return true;
  }

  function injectToggleStyles() {
    if (qs("#toi-lang-style")) return;
    var s = document.createElement("style");
    s.id = "toi-lang-style";
    s.textContent =
      "#toi-lang-switch{position:fixed;left:max(0.5rem,env(safe-area-inset-left));bottom:max(0.75rem,env(safe-area-inset-bottom));z-index:10045;" +
      "display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:0.12rem;padding:0.32rem 0.45rem;border-radius:999px;max-width:calc(100vw - 1rem);" +
      "background:rgba(12,22,32,0.94);border:1px solid rgba(212,175,55,0.4);box-shadow:0 8px 24px rgba(0,0,0,0.4);font-size:0.68rem;line-height:1.2;}" +
      "#toi-lang-switch .toi-lang-btn{background:none;border:none;color:#9aabba;font:inherit;font-weight:700;cursor:pointer;padding:0.18rem 0.26rem;min-width:1.55rem;}" +
      "#toi-lang-switch .toi-lang-btn.active{color:#e8d48b;}" +
      "#toi-lang-switch .toi-lang-sep{color:#5a6a78;}" +
      "@media (max-width:1279px){#toi-lang-switch{bottom:max(4.2rem,calc(env(safe-area-inset-bottom) + 3.4rem));}}" +
      "@media (max-width:380px){#toi-lang-switch{font-size:0.62rem;padding:0.28rem 0.35rem;border-radius:14px;}}";
    document.head.appendChild(s);
  }

  function goLang(lang) {
    lang = normalizeLang(lang) || "en";
    setStoredLang(lang);
    try {
      var u = new URL(window.location.href);
      u.searchParams.set("lang", lang);
      // force fresh load of English HTML (or translated packs)
      u.searchParams.set("v", "lang7");
      window.location.replace(u.toString());
    } catch (e) {
      window.location.href = "?lang=" + encodeURIComponent(lang) + "&v=lang7";
    }
  }

  function ensureLangToggle(current) {
    var bar = qs("#toi-lang-switch");
    if (bar) bar.parentNode.removeChild(bar);
    bar = document.createElement("div");
    bar.id = "toi-lang-switch";
    bar.setAttribute("role", "navigation");
    var aria = "Language";
    try {
      var dict = dictFor(current);
      if (dict && dict.lang && dict.lang.label) aria = dict.lang.label;
    } catch (e) {}
    bar.setAttribute("aria-label", aria);
    for (var i = 0; i < LANG_BUTTONS.length; i++) {
      if (i) {
        var sep = document.createElement("span");
        sep.className = "toi-lang-sep";
        sep.setAttribute("aria-hidden", "true");
        sep.textContent = "|";
        bar.appendChild(sep);
      }
      var btnEl = document.createElement("button");
      btnEl.type = "button";
      btnEl.setAttribute("data-lang", LANG_BUTTONS[i].id);
      btnEl.className = "toi-lang-btn";
      btnEl.textContent = LANG_BUTTONS[i].label;
      bar.appendChild(btnEl);
    }
    document.body.appendChild(bar);
    qsa(".toi-lang-btn", bar).forEach(function (btn) {
      var l = btn.getAttribute("data-lang");
      btn.classList.toggle("active", l === current);
      btn.addEventListener("click", function (ev) {
        ev.preventDefault();
        goLang(l);
      });
    });
  }

  function resolveLang() {
    // 1) Explicit URL always wins (?lang=en restores original English HTML)
    var param = getParamLang();
    if (param) {
      setStoredLang(param);
      return Promise.resolve(param);
    }

    // 2) User toggle preference (only after STORAGE_VER reset; not ancient stuck "ja")
    var stored = getStoredLang();
    if (stored) return Promise.resolve(stored);

    // 3) Geo-IP, then browser language — default English
    var hints = browserLangHints();
    return detectCountryCode().then(function (cc) {
      if (cc === "JP") return "ja";
      if (cc === "KR") return "ko";
      if (cc && ES_AMERICAS[cc]) return "es";
      if (cc && DE_COUNTRIES[cc]) return "de";
      if (cc && FR_COUNTRIES[cc]) return "fr";
      if (cc && RO_COUNTRIES[cc]) return "ro";
      // Browser language only if no country match (expat / preference)
      if (hints.ja) return "ja";
      if (hints.ko) return "ko";
      if (hints.es) return "es";
      if (hints.de) return "de";
      if (hints.fr) return "fr";
      if (hints.ro) return "ro";
      return "en";
    });
  }

  function showEnglish() {
    // English is the original HTML source — never replace it with another pack
    document.documentElement.lang = "en";
    document.documentElement.setAttribute("data-toi-lang", "en");
    window.TOI_I18N_ACTIVE = "en";
    window.TOI_I18N_STRINGS = null;
  }

  function boot() {
    resolveLang().then(function (lang) {
      injectToggleStyles();
      ensureLangToggle(lang || "en");

      // English: keep page exactly as authored in HTML (original English story)
      if (!lang || lang === "en") {
        showEnglish();
        try {
          document.dispatchEvent(new Event("toi-i18n-ready"));
        } catch (e) {}
        return;
      }

      var D = dictFor(lang);
      if (!D) {
        showEnglish();
        return;
      }

      var ok = applyDict(D, lang);
      if (!ok) showEnglish();
    });
  }

  window.TOI_i18n = {
    t: function (path) {
      var D = window.TOI_I18N_STRINGS;
      if (!D || window.TOI_I18N_ACTIVE === "en") return null;
      var parts = String(path).split(".");
      var cur = D;
      for (var i = 0; i < parts.length; i++) {
        if (!cur || cur[parts[i]] == null) return null;
        cur = cur[parts[i]];
      }
      return cur;
    },
    getLang: function () {
      return window.TOI_I18N_ACTIVE || "en";
    },
    setLang: goLang,
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
