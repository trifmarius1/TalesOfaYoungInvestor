/**
 * GitHub Pages does not send X-Frame-Options or a CSP header.
 * frame-ancestors in a meta tag is ignored, so hide the page when it is framed.
 */
(function () {
  "use strict";
  var framed = false;
  try {
    framed = window.top !== window.self;
  } catch (e) {
    framed = true;
  }
  if (!framed) return;
  var root = document.documentElement;
  if (root) root.setAttribute("hidden", "");
  try {
    window.top.location.replace(window.self.location.href);
  } catch (e2) {}
})();
