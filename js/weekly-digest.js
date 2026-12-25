/**
 * Secure loader for weekly market digests (same-origin JSON only).
 * Used by crypto-latest.html and sp500-latest.html.
 */
(function (global) {
  "use strict";

  var ALLOWED_LINK_HOSTS = {
    "bitcoin.org": true,
    "ethereum.org": true,
    "www.coindesk.com": true,
    "coindesk.com": true,
    "finance.yahoo.com": true,
    "www.reuters.com": true,
    "reuters.com": true,
    "www.cnbc.com": true,
    "cnbc.com": true,
    "www.wsj.com": true,
    "www.spglobal.com": true,
    "www.tradingview.com": true,
    "www.bloomberg.com": true,
    "www.goldmansachs.com": true,
    "www.schwab.com": true,
    "www.fidelity.com": true,
    "www.jpmorgan.com": true,
    "bitcoinfoundation.org": true,
    "coinpedia.org": true,
    "crypto.news": true,
    "www.marketpulse.com": true,
    "www.businessinsider.com": true,
    "www.forbes.com": true,
  };

  function safeJsonParse(text) {
    if (typeof text !== "string" || !text.length || text.length > 200000) {
      throw new Error("Invalid digest payload");
    }
    return JSON.parse(text, function (key, value) {
      if (key === "__proto__" || key === "constructor" || key === "prototype") {
        return undefined;
      }
      return value;
    });
  }

  function clip(s, max) {
    if (typeof s !== "string") return "";
    s = s.replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, "").trim();
    return s.length > max ? s.slice(0, max) : s;
  }

  function isHttpsUrl(url) {
    try {
      var u = new URL(url);
      if (u.protocol !== "https:") return false;
      if (u.username || u.password) return false;
      return !!ALLOWED_LINK_HOSTS[u.hostname.toLowerCase()];
    } catch (e) {
      return false;
    }
  }

  function validateDigest(data, expectedTopic) {
    if (!data || typeof data !== "object") throw new Error("Bad digest");
    if (data.version !== 1) throw new Error("Unsupported version");
    if (data.topic !== expectedTopic) throw new Error("Wrong topic");
    if (typeof data.weekOf !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(data.weekOf)) {
      throw new Error("Bad weekOf");
    }
    var out = {
      version: 1,
      topic: data.topic,
      weekOf: data.weekOf,
      updatedAt: clip(String(data.updatedAt || ""), 40),
      title: clip(data.title, 120),
      summary: clip(data.summary, 1200),
      technical: [],
      financial: [],
      headlines: [],
      disclaimer: clip(data.disclaimer, 400),
    };
    var i;
    var arr = Array.isArray(data.technical) ? data.technical : [];
    for (i = 0; i < Math.min(arr.length, 8); i++) {
      var t = clip(arr[i], 400);
      if (t) out.technical.push(t);
    }
    arr = Array.isArray(data.financial) ? data.financial : [];
    for (i = 0; i < Math.min(arr.length, 8); i++) {
      var f = clip(arr[i], 400);
      if (f) out.financial.push(f);
    }
    arr = Array.isArray(data.headlines) ? data.headlines : [];
    for (i = 0; i < Math.min(arr.length, 6); i++) {
      var h = arr[i];
      if (!h || typeof h !== "object") continue;
      var url = typeof h.url === "string" ? h.url : "";
      if (!isHttpsUrl(url)) continue;
      out.headlines.push({
        title: clip(h.title, 200),
        source: clip(h.source, 80),
        url: url,
        date: clip(String(h.date || ""), 12),
      });
    }
    if (!out.title || !out.summary) throw new Error("Missing title/summary");
    return out;
  }

  function el(tag, className) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    return node;
  }

  function renderList(ul, items) {
    while (ul.firstChild) ul.removeChild(ul.firstChild);
    items.forEach(function (text) {
      var li = el("li");
      li.textContent = text;
      ul.appendChild(li);
    });
  }

  function renderHeadlines(container, headlines) {
    while (container.firstChild) container.removeChild(container.firstChild);
    if (!headlines.length) {
      var p = el("p");
      p.textContent = "No verified headlines in this week’s file yet.";
      container.appendChild(p);
      return;
    }
    headlines.forEach(function (h) {
      var row = el("div", "headline-row");
      var a = el("a");
      a.href = h.url;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.textContent = h.title || h.url;
      row.appendChild(a);
      var meta = el("div", "headline-meta");
      meta.textContent =
        (h.source || "Source") + (h.date ? " · " + h.date : "");
      row.appendChild(meta);
      container.appendChild(row);
    });
  }

  function paintDigest(root, data) {
    root.textContent = "";

    var badge = el("p", "week-badge");
    var updatedDate = data.updatedAt ? data.updatedAt.slice(0, 10) : data.weekOf;
    var ageDays = null;
    if (updatedDate) {
      var parsedMs = Date.parse(updatedDate + "T00:00:00Z");
      if (Number.isFinite(parsedMs)) {
        ageDays = Math.floor((Date.now() - parsedMs) / 86400000);
      }
    }
    var statusLabel =
      ageDays !== null && ageDays > 10
        ? " · refresh due (" + ageDays + "d old)"
        : " · automated weekly";
    badge.textContent =
      "Weekly digest · week of " +
      data.weekOf +
      (updatedDate ? " · last updated " + updatedDate : "") +
      statusLabel;
    if (ageDays !== null && ageDays > 10) {
      badge.style.color = "#f59e0b";
    }
    root.appendChild(badge);

    var h = el("h3");
    h.textContent = data.title;
    root.appendChild(h);

    var sum = el("p", "week-summary");
    sum.textContent = data.summary;
    root.appendChild(sum);

    var hTech = el("h4");
    hTech.textContent = "This week — technical";
    root.appendChild(hTech);
    var ulT = el("ul");
    renderList(ulT, data.technical);
    root.appendChild(ulT);

    var hFin = el("h4");
    hFin.textContent = "This week — financial";
    root.appendChild(hFin);
    var ulF = el("ul");
    renderList(ulF, data.financial);
    root.appendChild(ulF);

    var hNews = el("h4");
    hNews.textContent = "Selected headlines (external)";
    root.appendChild(hNews);
    var news = el("div", "headlines");
    renderHeadlines(news, data.headlines);
    root.appendChild(news);

    var disc = el("p", "note");
    disc.textContent =
      data.disclaimer ||
      "Educational weekly summary only. Not financial advice.";
    root.appendChild(disc);
  }

  function embeddedDigest(topic) {
    if (topic === "crypto" && global.TOI_WEEKLY_CRYPTO) return global.TOI_WEEKLY_CRYPTO;
    if (topic === "sp500" && global.TOI_WEEKLY_SP500) return global.TOI_WEEKLY_SP500;
    return null;
  }

  /**
   * @param {object} opts
   * @param {string} opts.path - same-origin path e.g. data/weekly-crypto.json
   * @param {string} opts.topic - 'crypto' | 'sp500'
   * @param {string} opts.rootId - container element id
   */
  function loadWeeklyDigest(opts) {
    var root = document.getElementById(opts.rootId);
    if (!root) return Promise.resolve();

    var path = opts.path;
    if (typeof path !== "string" || path.indexOf("..") !== -1 || path.charAt(0) === "/") {
      root.textContent = "Digest path rejected.";
      return Promise.resolve();
    }
    if (path !== "data/weekly-crypto.json" && path !== "data/weekly-sp500.json") {
      root.textContent = "Digest path not allowlisted.";
      return Promise.resolve();
    }

    // 1) Prefer embedded data (works with double-click / file:// and http server)
    try {
      var emb = embeddedDigest(opts.topic);
      if (emb) {
        paintDigest(root, validateDigest(emb, opts.topic));
        return Promise.resolve();
      }
    } catch (e1) {
      /* fall through to fetch */
    }

    // 2) Fetch JSON when served over http:// (python -m http.server, hosting, etc.)
    return fetch(path, {
      cache: "no-store",
      credentials: "omit",
      mode: "same-origin",
    })
      .then(function (res) {
        if (!res.ok) throw new Error("HTTP " + res.status);
        return res.text();
      })
      .then(function (text) {
        paintDigest(root, validateDigest(safeJsonParse(text), opts.topic));
      })
      .catch(function () {
        root.textContent = "";
        var p = el("p", "note");
        p.textContent =
          "Weekly digest could not be loaded. Live prices may still work. Prefer opening the site with start-site.bat (http://127.0.0.1:8080/) or ensure js/weekly-*-data.js is present.";
        root.appendChild(p);
      });
  }

  global.TOIWeeklyDigest = {
    load: loadWeeklyDigest,
  };
})(window);
