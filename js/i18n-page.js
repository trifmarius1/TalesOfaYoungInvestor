/**
 * Subpage chrome for ja / ko / es / de / fr / ro after i18n.js sets TOI_I18N_ACTIVE.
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
    if (!path || path === "index.html") path = "/";

    var titles = {
      ja: {
        "crypto-latest.html": "ビットコイン & イーサリアム — 最新",
        "sp500-latest.html": "S&P 500 — 最新",
        "tales-whitepaper.html": "若き投資家の物語 — ホワイトペーパー",
        "crypto-whitepapers.html": "ビットコイン & イーサリアム ホワイトペーパー",
        "wall-street-sp500-history.html": "ウォール街とS&P 500の始まり",
        "sitemap.html": "サイトマップ",
        "404.html": "ページが見つかりません",
      },
      ko: {
        "crypto-latest.html": "비트코인 & 이더리움 — 최신",
        "sp500-latest.html": "S&P 500 — 최신",
        "tales-whitepaper.html": "젊은 투자자의 이야기 — 백서",
        "crypto-whitepapers.html": "비트코인 & 이더리움 백서",
        "wall-street-sp500-history.html": "월스트리트와 S&P 500의 시작",
        "sitemap.html": "사이트맵",
        "404.html": "페이지를 찾을 수 없습니다",
      },
      es: {
        "crypto-latest.html": "Bitcoin y Ethereum — actualidad",
        "sp500-latest.html": "S&P 500 — actualidad",
        "tales-whitepaper.html": "Relatos de un joven inversor — white paper",
        "crypto-whitepapers.html": "White papers de Bitcoin y Ethereum",
        "wall-street-sp500-history.html": "Wall Street y el origen del S&P 500",
        "sitemap.html": "Mapa del sitio",
        "404.html": "Página no encontrada",
      },
      de: {
        "crypto-latest.html": "Bitcoin und Ethereum — aktuell",
        "sp500-latest.html": "S&P 500 — aktuell",
        "tales-whitepaper.html": "Geschichten eines jungen Investors — Whitepaper",
        "crypto-whitepapers.html": "Whitepapers zu Bitcoin und Ethereum",
        "wall-street-sp500-history.html": "Wall Street und der Ursprung des S&P 500",
        "sitemap.html": "Sitemap",
        "404.html": "Seite nicht gefunden",
      },
      fr: {
        "crypto-latest.html": "Bitcoin et Ethereum — actualité",
        "sp500-latest.html": "S&P 500 — actualité",
        "tales-whitepaper.html": "Récits d'un jeune investisseur — livre blanc",
        "crypto-whitepapers.html": "Livres blancs Bitcoin et Ethereum",
        "wall-street-sp500-history.html": "Wall Street et les origines du S&P 500",
        "sitemap.html": "Plan du site",
        "404.html": "Page introuvable",
      },
      ro: {
        "crypto-latest.html": "Bitcoin și Ethereum — actualitate",
        "sp500-latest.html": "S&P 500 — actualitate",
        "tales-whitepaper.html": "Poveștile unui tânăr investitor — white paper",
        "crypto-whitepapers.html": "White papers Bitcoin și Ethereum",
        "wall-street-sp500-history.html": "Wall Street și originile S&P 500",
        "sitemap.html": "Harta site-ului",
        "404.html": "Pagina nu a fost găsită",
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
        de: "Die deutsche Fassung der Geschichte finden Sie auf der Startseite (Kapitel). Diese Seite ist die vollständige englische Originalfassung.",
        fr: "Vous pouvez lire l'histoire en français sur la page d'accueil (chapitres). Cette page est l'enregistrement intégral en anglais.",
        ro: "Puteți citi povestea în română pe pagina de start (capitole). Această pagină este înregistrarea completă în engleză.",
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

    if (path === "sitemap.html") {
      var sitemapLead = {
        ja: "『若き投資家の物語』の公開教育ページ一覧です。",
        ko: "젊은 투자자의 이야기의 공개 교육 페이지 목록입니다.",
        es: "Todas las páginas educativas públicas de Relatos de un joven inversor.",
        de: "Alle öffentlichen Bildungsseiten von Geschichten eines jungen Investors.",
        fr: "Toutes les pages éducatives publiques de Récits d'un jeune investisseur.",
        ro: "Toate paginile educaționale publice ale Poveștile unui tânăr investitor.",
      };
      var sitemapBack = {
        ja: "← ホーム",
        ko: "← 홈",
        es: "← Inicio",
        de: "← Startseite",
        fr: "← Accueil",
        ro: "← Acasă",
      };
      var sitemapLinks = {
        ja: [
          "ホーム — 若き投資家の物語",
          "ビットコイン & イーサリアム — 最新の概要",
          "S&P 500 — 最新の概要",
          "全文ホワイトペーパー / 記録",
          "ビットコイン & イーサリアム ホワイトペーパー",
          "ウォール街とS&P 500の歴史",
          "ビットコイン寄付（サイト支援）",
          "追悼",
        ],
        ko: [
          "홈 — 젊은 투자자의 이야기",
          "비트코인 & 이더리움 — 최신 개요",
          "S&P 500 — 최신 개요",
          "전체 백서 / 기록",
          "비트코인 & 이더리움 백서",
          "월스트리트와 S&P 500 역사",
          "비트코인 기부 (사이트 후원)",
          "추모",
        ],
        es: [
          "Inicio — Relatos de un joven inversor",
          "Bitcoin y Ethereum — vista actual",
          "S&P 500 — vista actual",
          "White paper / transcripción completa",
          "White papers de Bitcoin y Ethereum",
          "Historia de Wall Street y el S&P 500",
          "Donaciones en Bitcoin (apoyar el sitio)",
          "En memoria",
        ],
        de: [
          "Startseite — Geschichten eines jungen Investors",
          "Bitcoin und Ethereum — aktuelle Übersicht",
          "S&P 500 — aktuelle Übersicht",
          "Vollständiges Whitepaper / Transkript",
          "Whitepapers zu Bitcoin und Ethereum",
          "Geschichte von Wall Street und S&P 500",
          "Bitcoin-Spenden (Website unterstützen)",
          "In liebevoller Erinnerung",
        ],
        fr: [
          "Accueil — Récits d'un jeune investisseur",
          "Bitcoin et Ethereum — aperçu actuel",
          "S&P 500 — aperçu actuel",
          "Livre blanc / transcription complète",
          "Livres blancs Bitcoin et Ethereum",
          "Histoire de Wall Street et du S&P 500",
          "Dons en Bitcoin (soutenir le site)",
          "En mémoire",
        ],
        ro: [
          "Acasă — Poveștile unui tânăr investitor",
          "Bitcoin și Ethereum — prezentare actuală",
          "S&P 500 — prezentare actuală",
          "White paper / transcriere completă",
          "White papers Bitcoin și Ethereum",
          "Istoria Wall Street și S&P 500",
          "Donații Bitcoin (susține site-ul)",
          "În memorie",
        ],
      };
      var leadEl = document.querySelector("main p");
      if (leadEl && sitemapLead[lang]) leadEl.textContent = sitemapLead[lang];
      if (back && sitemapBack[lang]) back.textContent = sitemapBack[lang];
      var items = document.querySelectorAll("main li a");
      var labels = sitemapLinks[lang];
      if (labels) {
        for (var i = 0; i < items.length && i < labels.length; i++) {
          items[i].textContent = labels[i];
        }
      }
    }

    if (path === "404.html") {
      var nf = {
        ja: {
          body: "このリンクは存在しないか、移動されました。教育ストーリー、ライブ価格、ビットコイン寄付はホームページにあります。",
          home: "ホームへ戻る",
          donate: "寄付",
          crypto: "暗号資産ハブ",
        },
        ko: {
          body: "이 링크는 없거나 옮겨졌습니다. 교육 이야기, 실시간 시세, 비트코인 기부는 홈페이지에 있습니다.",
          home: "홈으로",
          donate: "후원",
          crypto: "암호화폐 허브",
        },
        es: {
          body: "Este enlace no existe o se ha movido. La historia educativa, los precios en vivo y las donaciones en Bitcoin siguen en la página de inicio.",
          home: "Volver al inicio",
          donate: "Donaciones",
          crypto: "Hub cripto",
        },
        de: {
          body: "Dieser Link fehlt oder wurde verschoben. Die Bildungsgeschichte, Live-Preise und Bitcoin-Spenden finden Sie weiterhin auf der Startseite.",
          home: "Zur Startseite",
          donate: "Spenden",
          crypto: "Krypto-Hub",
        },
        fr: {
          body: "Ce lien est introuvable ou a été déplacé. Le récit éducatif, les cours en direct et les dons en Bitcoin restent sur la page d'accueil.",
          home: "Retour à l'accueil",
          donate: "Dons",
          crypto: "Hub crypto",
        },
        ro: {
          body: "Acest link lipsește sau a fost mutat. Povestea educațională, prețurile live și donațiile Bitcoin sunt în continuare pe pagina de start.",
          home: "Înapoi acasă",
          donate: "Donații",
          crypto: "Hub cripto",
        },
      };
      var copy = nf[lang];
      if (copy) {
        var p = document.querySelector(".card p");
        if (p) p.textContent = copy.body;
        var links = document.querySelectorAll(".card a");
        if (links[0]) links[0].textContent = copy.home;
        if (links[1]) links[1].textContent = copy.donate;
        if (links[2]) links[2].textContent = copy.crypto;
      }
    }
  }

  function wait() {
    if (window.TOI_I18N_ACTIVE) {
      apply();
      return;
    }
    function onReady() {
      document.removeEventListener("toi-i18n-ready", onReady);
      apply();
    }
    document.addEventListener("toi-i18n-ready", onReady);
    var n = 0;
    var t = setInterval(function () {
      n++;
      if (window.TOI_I18N_ACTIVE || n > 50) {
        clearInterval(t);
        document.removeEventListener("toi-i18n-ready", onReady);
        apply();
      }
    }, 50);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", wait);
  } else {
    wait();
  }
})();
