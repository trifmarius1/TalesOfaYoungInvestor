(function () {
  "use strict";
  var raw = (window.location.pathname || "").toLowerCase().replace(/\/+$/, "");
  var routes = {
    "/index": "/",
    "/home": "/",
    "/crypto": "/crypto-latest.html",
    "/crypto-latest": "/crypto-latest.html",
    "/sp500": "/sp500-latest.html",
    "/sp500-latest": "/sp500-latest.html",
    "/spx": "/sp500-latest.html",
    "/whitepaper": "/tales-whitepaper.html",
    "/tales-whitepaper": "/tales-whitepaper.html",
    "/whitepapers": "/crypto-whitepapers.html",
    "/crypto-whitepapers": "/crypto-whitepapers.html",
    "/history": "/wall-street-sp500-history.html",
    "/wall-street": "/wall-street-sp500-history.html",
    "/wall-street-sp500-history": "/wall-street-sp500-history.html",
    "/sitemap": "/sitemap.html"
  };
  if (routes[raw]) {
    window.location.replace(routes[raw] + (window.location.search || "") + (window.location.hash || ""));
  }
})();
