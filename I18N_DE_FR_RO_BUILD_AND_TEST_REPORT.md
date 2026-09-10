# Tales of a Young Investor — German, French, Romanian

Build and test report (technical).

- Generated (UTC): 2026-09-10T18:50:54.030432+00:00
- Test base: `http://127.0.0.1:8780`
- Elapsed: 36.3s
- Results: **270 PASS**, **0 FAIL**, **0 WARN**, **0 SKIP** — 270 cases

## 1. What was built

The site already translated the homepage and chrome into Japanese, Korean, and Spanish using client-side packs (`js/i18n-*.js`) plus `js/i18n.js`. This work adds **German (`de`)**, **French (`fr`)**, and **Romanian (`ro`)** the same way: English HTML stays the source of truth; the visitor’s language is applied in the browser.

### 1.1 New files

| File | Role |
|---|---|
| `js/i18n-de.js` | German strings (`window.TOI_I18N_DE`) |
| `js/i18n-fr.js` | French strings (`window.TOI_I18N_FR`) |
| `js/i18n-ro.js` | Romanian strings (`window.TOI_I18N_RO`) |
| `scripts/validate_i18n_packs.js` | Node VM pack validator (key parity, diacritics, HTML) |
| `scripts/run_i18n_full_suite.py` | Full regression / performance / load / stress / UI suite |

### 1.2 Engine (`js/i18n.js`)

- Supported languages: `en | ja | ko | es | de | fr | ro`.
- Preference cookie version bumped to `7` so old stored language prefs are cleared once.
- URL still wins: `?lang=de`, `?lang=fr`, `?lang=ro` (aliases `deu/ger`, `fra/fre`, `ron/rum`).
- Geo-IP (same three providers as before):
  - German: `DE`, `AT`, `LI` (Switzerland/Belgium/Luxembourg left to browser language because they are multilingual).
  - French: `FR`, `MC`.
  - Romanian: `RO`, `MD`.
- Browser `Accept-Language` / `navigator.languages` also maps `de-*`, `fr-*`, `ro-*`.
- Language bar buttons: `EN | JA | KO | ES | DE | FR | RO`, wrapping on narrow screens, lifted above the chat button on mobile, `aria-label` localized when the pack provides `lang.label`.
- Safety: a pack is refused if the brand title does not match the expected language (prevents a wrong file from painting German as French, etc.).

### 1.3 Subpages (`js/i18n-page.js`)

Titles, H1, sitemap labels, 404 copy, and the white-paper “read the story on the home page” note were extended to DE/FR/RO (and sitemap/404 were also completed for JA/KO/ES).

### 1.4 HTML / SEO

- Every public HTML page loads the three new packs with cache-buster `?v=7`.
- `hreflang` alternates added for `de`, `fr`, `ro` on content pages.
- Open Graph `og:locale:alternate` added on the home page.
- `sitemap.html` and `404.html` now load the i18n engine so the language bar works there too.
- XML sitemap `lastmod` set to 2026-09-10.

### 1.5 Translation notes (checked and rechecked)

| Topic | German | French | Romanian |
|---|---|---|---|
| Brand | Geschichten eines jungen Investors | Récits d'un jeune investisseur | Poveștile unui tânăr investitor |
| Retail investor | Privatanleger | investisseur particulier | investitor de retail |
| White paper | Whitepaper | livre blanc | white paper (same loan as Spanish) |
| Reader address | Sie (advice / legal) | vous | tu (personal, matching Spanish) |
| HODL | kept, explained as halten (HODL) | kept | kept as a face HODL |
| Proper nouns | Bitcoin, Ethereum, Kraken, S&P 500, YouTube, Wall Street | same | same |
| Romanian letters | — | — | comma-below **ș/ț** (U+0219/U+021B), not cedilla ş/ţ |
| Father’s quote | plural *ihr* (two sons) | plural *vous* | plural *voi* |

Legal/donation wording was translated conservatively: donations remain voluntary Bitcoin-only, no return, not investment advice. Disclaimers state high risk of total loss.

## 2. How language switching works

1. Visitor opens any page.
2. Packs load, then `i18n.js` runs `resolveLang()`: URL `?lang=` → `localStorage` → geo-IP → browser language → English.
3. English leaves the original HTML alone.
4. Any other language calls `applyDict()`, which writes nav, hero, six chapters, memory, audience, donations, disclaimer, footer, chat, and live-price status strings.
5. Subpages also run `i18n-page.js` for title/H1/back link.
6. Clicking DE/FR/RO reloads with `?lang=` and `v=lang7` so caches do not stick on an old language.

## 3. Test plan and cases

Cases are in `data/i18n_full_suite_results.json`. Areas:

| Area | What it proves |
|---|---|
| static | Files, syntax, IDs, hreflang, v=7 includes |
| packs | Key parity vs Spanish, diacritics, no empty strings, no pack cross-talk |
| translation | Exact brand/nav/disclaimer markers; Bitcoin/2017 preserved |
| http / functional | Every public page and pack is 200; `?lang=` pages load packs |
| ux | Switcher wrap, safe-area, 7 buttons, contrast, keyboard focus |
| performance | File size budget and local TTFB |
| load | 200 concurrent-ish requests, 20 workers |
| stress | 500 requests, 50 workers, error rate ≤ 2% |
| browser | Playwright (if installed): real DOM brand text, click FR, mobile bounds |
| regression | English source still English; pack globals unique |

### 3.1 Results by area

| Area | PASS | FAIL | WARN | SKIP |
|---|---:|---:|---:|---:|
| browser | 39 | 0 | 0 | 0 |
| functional | 37 | 0 | 0 | 0 |
| http | 21 | 0 | 0 | 0 |
| load | 1 | 0 | 0 | 0 |
| packs | 50 | 0 | 0 | 0 |
| performance | 18 | 0 | 0 | 0 |
| regression | 2 | 0 | 0 | 0 |
| seo | 21 | 0 | 0 | 0 |
| static | 36 | 0 | 0 | 0 |
| stress | 1 | 0 | 0 | 0 |
| translation | 30 | 0 | 0 | 0 |
| ux | 14 | 0 | 0 | 0 |

### 3.2 Failures

None.

## 4. Performance, load, stress

These run against the **local static server**, not production CDNs. They prove the new packs do not explode payload or break the server under concurrent `GET`s. They are not a substitute for Cloudflare/production load tests.

- `PF-SIZE-i18n.js` PASS: On-disk size i18n.js — 20819 bytes
- `PF-SIZE-i18n-page.js` PASS: On-disk size i18n-page.js — 11812 bytes
- `PF-SIZE-i18n-ja.js` PASS: On-disk size i18n-ja.js — 13790 bytes
- `PF-SIZE-i18n-ko.js` PASS: On-disk size i18n-ko.js — 12013 bytes
- `PF-SIZE-i18n-es.js` PASS: On-disk size i18n-es.js — 12090 bytes
- `PF-SIZE-i18n-de.js` PASS: On-disk size i18n-de.js — 12854 bytes
- `PF-SIZE-i18n-fr.js` PASS: On-disk size i18n-fr.js — 13336 bytes
- `PF-SIZE-i18n-ro.js` PASS: On-disk size i18n-ro.js — 12827 bytes
- `PF-BUDGET-NEW` PASS: New DE+FR+RO pack budget — 39017 bytes combined
- `PF-HOME-TTFB` PASS: Home TTFB (local) — n=8 median=1.9ms mean=1.9ms max=2.6ms
- `PF-TTFB-/js/i18n.js` PASS: TTFB /js/i18n.js — 5.5ms 20819B
- `PF-TTFB-/js/i18n-ja.js` PASS: TTFB /js/i18n-ja.js — 6.5ms 13790B
- `PF-TTFB-/js/i18n-ko.js` PASS: TTFB /js/i18n-ko.js — 3.3ms 12013B
- `PF-TTFB-/js/i18n-es.js` PASS: TTFB /js/i18n-es.js — 2.4ms 12090B
- `PF-TTFB-/js/i18n-de.js` PASS: TTFB /js/i18n-de.js — 2.2ms 12854B
- `PF-TTFB-/js/i18n-fr.js` PASS: TTFB /js/i18n-fr.js — 2.3ms 13336B
- `PF-TTFB-/js/i18n-ro.js` PASS: TTFB /js/i18n-ro.js — 2.1ms 12827B
- `PF-TTFB-/js/i18n-page.js` PASS: TTFB /js/i18n-page.js — 2.8ms 11812B
- `LD-01` PASS: Load 200 requests / 20 workers — ok=200 fail=0 296.4 rps elapsed=0.67s p95=509.9ms
- `STRESS-01` PASS: Stress 500 requests / 50 workers — ok=500 fail=0 error_rate=0.00% 420.6 rps elapsed=1.19s

## 5. UI / UX

- Seven compact ISO codes instead of native names, so the bar still fits a phone.
- `flex-wrap` + a slightly smaller font under 380px.
- On viewports ≤1279px the bar sits above the live-chat button (same pattern as before).
- Active language uses the site gold (`#e8d48b`).
- Screen readers get `role="navigation"` and a localized `aria-label` (Sprache / Langue / Limbă).
- Subpages keep a translated back link; the white paper remains English source with a localized note.

## 6. How to re-run

```bat
start-site.bat
python scripts/run_i18n_full_suite.py --base http://127.0.0.1:8080
python scripts/verify_english_source.py
python scripts/check_i18n_packs.py
```

Optional browser layer (after `pip install playwright` and `python -m playwright install chromium`):

```bat
python scripts/run_i18n_full_suite.py --base http://127.0.0.1:8080
```

Manual spot-check: open `/?lang=de`, `/?lang=fr`, `/?lang=ro`, then EN, and walk chapters, donations copy-address, live chat panel, crypto hub, S&P hub, sitemap, 404.

## 7. Recheck

Re-run this script after any i18n change. JSON from this run is the evidence pack.

Companion suites (same local server):

- `python scripts/run_live_chat_regression.py`
- `set TOI_TEST_BASE=http://127.0.0.1:8080` then `python scripts/run_usability_localization_tests.py`

Subpage titles are applied by `i18n-page.js` on `toi-i18n-ready`. The engine does not write the home meta title onto pages that lack `.hero` + `.brand-title`.

