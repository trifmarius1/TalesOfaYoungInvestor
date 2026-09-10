# Security audit, fixes, and full-site retest

Date: 2026-09-10  
Site: Tales of a Young Investor (static HTML/JS)

## Verdict

No critical secrets, no `eval` / `document.write` / `javascript:` URLs, no open `target=_blank` without `noopener`. Issues that *were* found were fixed and retested.

Final local recheck (after fixes):

| Suite | Result |
|---|---|
| Security + UI/buttons/languages (`run_security_and_full_site_suite.py`) | **73 PASS / 0 FAIL** |
| Live-chat regression | **PASS** (exit 0; same suite as before plus new packs) |
| i18n DE/FR/RO + existing JA/KO/ES | **270 PASS / 0 FAIL** |
| Usability + localization + devices | **14/14, 12/12, 11/11** |

Evidence JSON: `data/security_full_site_results.json`, `data/i18n_full_suite_results.json`, `data/live_chat_regression_results.json`.

## What was wrong (and fixed)

1. **XSS surface in translations** — `setHtml()` assigned `innerHTML` from language packs. A tampered pack could run script. Now: `DOMParser` + whitelist (`strong`, `em`, `span.label` only).
2. **Language bar `innerHTML`** — rebuilt with `createElement` / `textContent`.
3. **Donation-address copy** — copy now runs only if the visible address, `data-address`, and the canonical `1AmTVdmFK4uB2zy6KfcJRRrRxeNpt2PDpA` all match (DOM-skimming defense).
4. **CSP drift** — `_headers` and `.htaccess` were missing geo-IP hosts (`get.geojs.io`, `ipapi.co`, `ipwho.is`) and still listed dead `stooq.com`. If those files are applied by a host, language detection and Tawk would fight the HTML CSP. They now match `index.html`.
5. **External fetch** — HTTPS required off-origin; jina no longer wraps `http://` Yahoo URLs.
6. **crypto-latest / sp500-latest** — fetch host allowlists (Binance/Coinbase; Yahoo/jina).
7. **Invalid Tawk `crossorigin="*"`** — removed (not a valid CORS value).
8. **Geo-IP** — country codes must be exactly two A–Z letters.
9. **404 / sitemap** — added `nosniff` and referrer policy (other pages already had them).
10. **Hosting headers** — HSTS, CORP, `X-Permitted-Cross-Domain-Policies: none`; `.htaccess` also denies `.py/.ps1/.bat/docx` if Apache is used.

## What was already solid

- No site passwords; Tawk Property/Widget IDs are public by design.
- `safeJsonParse` strips `__proto__` / `constructor` / `prototype`.
- `window.open` and chart error links are allowlisted.
- Weekly digest: https-only headlines, host allowlist, `textContent` renderer.
- TradingView iframe: fixed SPY symbol, sandbox, no-referrer.
- Tawk loads only after click, IDs validated `[A-Za-z0-9]`.
- CSP `frame-ancestors 'self'` on every public HTML page.

## Residual risk (honest)

This is a **static** site. There is no login, database, or payment API to steal from the HTML itself.

- GitHub Pages with `.nojekyll` publishes the repo folder. `robots.txt` Disallow is **not** an access control. Do not put Tawk passwords or private keys in this project.
- Third parties (Fonts, Binance, Coinbase, Yahoo, jina, TradingView, Tawk) are trusted when used.
- CSP still needs `'unsafe-inline'` for the current static design.
- Python `http.server` does not apply `.htaccess` / `_headers`. GitHub Pages uses the HTML meta CSP on each page.

## Browser checks that passed after the fix

- Nav (8 section links), BTC/ETH/SPY cards, chat FAB, copy-donation, language bar.
- Chat opens and closes; Bitcoin chart modal opens; Escape path present.
- Donation copy produced the “Address copied…” status; displayed address matches canonical.
- Languages: EN, DE, FR, RO, ES, JA, KO (brand + donate label).
- Mobile 390×844: language bar fully on-screen; chat FAB visible.
- Crypto hub in French: `Bitcoin et Ethereum — actualité`.

## How to re-run

```bat
python -m http.server 8765 --bind 127.0.0.1 --directory .
set TOI_TEST_BASE=http://127.0.0.1:8765
python scripts/run_security_and_full_site_suite.py
python scripts/run_live_chat_regression.py
python scripts/run_i18n_full_suite.py --base http://127.0.0.1:8765
python scripts/run_usability_localization_tests.py
```
