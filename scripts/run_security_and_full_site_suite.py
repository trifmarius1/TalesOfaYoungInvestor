#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Security + full-site regression for Tales of a Young Investor.

Covers: XSS patterns, secrets, CSP sync, donation address, fetch allowlists,
noopener, i18n sanitizer, HTTP smoke, Playwright UI/UX/languages/buttons.

Writes data/security_full_site_results.json
Exit 0 if no FAIL.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "security_full_site_results.json"
BASE = os.environ.get("TOI_TEST_BASE", "http://127.0.0.1:8080")
BTC = "1AmTVdmFK4uB2zy6KfcJRRrRxeNpt2PDpA"
PUBLIC_HTML = [
    "index.html",
    "crypto-latest.html",
    "sp500-latest.html",
    "tales-whitepaper.html",
    "crypto-whitepapers.html",
    "wall-street-sp500-history.html",
    "sitemap.html",
    "404.html",
]
results: list[dict] = []


def rec(cid, name, status, detail, area):
    results.append(
        {"id": cid, "name": name, "status": status, "detail": detail, "area": area}
    )
    print(f"  [{status}] {cid} {name} — {str(detail)[:160]}")


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_static_security():
    print("\n=== STATIC SECURITY ===")
    skip_dirs = {".git", "data", "scripts"}
    skip_names = {
        "Security_Testing_Report.html",
        "I18N_DE_FR_RO_BUILD_AND_TEST_REPORT.md",
    }
    eval_hits = []
    write_hits = []
    jsurl_hits = []
    pwd_hits = []
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        if any(part in skip_dirs for part in p.parts):
            continue
        if p.name in skip_names or p.suffix.lower() in {".pdf", ".docx", ".jpg", ".png", ".json"}:
            continue
        if p.suffix.lower() not in {".html", ".js", ".txt", ".xml"}:
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        rel = str(p.relative_to(ROOT)).replace("\\", "/")
        if re.search(r"\beval\s*\(", text) and "Security_Testing" not in rel:
            eval_hits.append(rel)
        if "document.write(" in text:
            write_hits.append(rel)
        if re.search(r"javascript:", text, re.I) and "application/ld+json" not in text:
            jsurl_hits.append(rel)
        if re.search(r"(tawk.?password|api_secret|private_key\s*=)", text, re.I):
            pwd_hits.append(rel)
    rec("SEC-EVAL", "No eval() in site files", "PASS" if not eval_hits else "FAIL", eval_hits or "none", "security")
    rec("SEC-DOCWRITE", "No document.write", "PASS" if not write_hits else "FAIL", write_hits or "none", "security")
    rec("SEC-JSURL", "No javascript: URLs", "PASS" if not jsurl_hits else "FAIL", jsurl_hits or "none", "security")
    rec("SEC-SECRETS", "No embedded passwords/secrets", "PASS" if not pwd_hits else "FAIL", pwd_hits or "none", "security")

    cfg = read("js/contact-config.js")
    rec(
        "SEC-TAWK-PUBLIC",
        "contact-config has only public IDs",
        "PASS" if "tawkPropertyId" in cfg and "password" not in cfg.lower() else "FAIL",
        "public widget IDs",
        "security",
    )

    i18n = read("js/i18n.js")
    rec(
        "SEC-I18N-SANITIZE",
        "i18n rich text uses DOMParser whitelist",
        "PASS" if "DOMParser" in i18n and "RICH_TAGS" in i18n and "el.innerHTML" not in i18n else "FAIL",
        "strong/em/span.label only",
        "security",
    )
    rec(
        "SEC-LANG-DOM",
        "Language switcher built with DOM APIs",
        "PASS" if "createElement(\"button\")" in i18n and "bar.innerHTML" not in i18n else "FAIL",
        "no innerHTML for lang bar",
        "security",
    )
    rec(
        "SEC-GEO-CC",
        "Geo country codes validated as AA",
        "PASS" if r"/^[A-Z]{2}$/" in i18n or "/^[A-Z]{2}$/.test(cc)" in i18n else "FAIL",
        "ISO 3166-1 alpha-2 only",
        "security",
    )

    index = read("index.html")
    rec(
        "SEC-BTC-CANON",
        "Canonical BTC address in HTML + copy guard",
        "PASS"
        if BTC in index
        and "CANONICAL_BTC" in index
        and "Donation address mismatch" in index
        and index.count(BTC) >= 3
        else "FAIL",
        BTC,
        "security",
    )
    rec(
        "SEC-FETCH-HTTPS",
        "External fetch requires HTTPS",
        "PASS" if "Blocked non-HTTPS fetch" in index else "FAIL",
        "assertAllowedFetchUrl",
        "security",
    )
    rec(
        "SEC-NO-HTTP-JINA",
        "Jina proxy only wraps https targets",
        "PASS" if "r.jina.ai/http://" not in index else "FAIL",
        "https-only proxy",
        "security",
    )
    rec(
        "SEC-TAWK-CORS",
        "Tawk script has no invalid crossorigin=*",
        "PASS" if 'crossorigin", "*"' not in index and "crossorigin=\"*\"" not in index else "FAIL",
        "invalid CORS attr removed",
        "security",
    )

    blank_fail = []
    for name in PUBLIC_HTML:
        html = read(name)
        for m in re.finditer(r'target="_blank"(?![^>]*rel=)', html):
            snippet = html[max(0, m.start() - 40) : m.end() + 80]
            if "noopener" not in snippet:
                blank_fail.append(f"{name}")
        # every target=_blank should include noopener nearby
        for m in re.finditer(r"<a\b[^>]*target=\"_blank\"[^>]*>", html, re.I):
            tag = m.group(0)
            if "noopener" not in tag:
                blank_fail.append(f"{name}:{tag[:60]}")
    rec(
        "SEC-NOOPENER",
        "All target=_blank use noopener",
        "PASS" if not blank_fail else "FAIL",
        blank_fail[:6] or "ok",
        "security",
    )

    for name in PUBLIC_HTML:
        html = read(name)
        rec(
            f"SEC-CSP-{name}",
            f"{name} has CSP + frame-ancestors",
            "PASS" if "Content-Security-Policy" in html and "frame-ancestors" in html else "FAIL",
            "meta CSP",
            "security",
        )
        rec(
            f"SEC-NOSNIFF-{name}",
            f"{name} nosniff",
            "PASS" if "X-Content-Type-Options" in html and "nosniff" in html else "FAIL",
            "meta nosniff",
            "security",
        )

    headers = read("_headers")
    ht = read(".htaccess")
    rec(
        "SEC-CSP-GEO-HEADERS",
        "_headers allows geo IP hosts",
        "PASS" if "get.geojs.io" in headers and "ipapi.co" in headers and "ipwho.is" in headers else "FAIL",
        "language geo-IP",
        "security",
    )
    rec(
        "SEC-NO-STOOQ",
        "Dead Stooq host removed from CSP",
        "PASS" if "stooq.com" not in headers and "stooq.com" not in ht and "stooq.com" not in index else "FAIL",
        "stooq gone",
        "security",
    )
    rec(
        "SEC-HTACCESS-GEO",
        ".htaccess CSP includes geo + tawk form-action",
        "PASS" if "get.geojs.io" in ht and "form-action 'self' https://*.tawk.to" in ht else "FAIL",
        "synced with index",
        "security",
    )
    rec(
        "SEC-HSTS",
        "HSTS declared for HTTPS hosts",
        "PASS" if "Strict-Transport-Security" in headers and "Strict-Transport-Security" in ht else "FAIL",
        "max-age=31536000",
        "security",
    )

    crypto = read("crypto-latest.html")
    spy = read("sp500-latest.html")
    rec(
        "SEC-CRYPTO-HOSTS",
        "crypto-latest fetch host allowlist",
        "PASS" if "ALLOWED_HOSTS" in crypto and "assertHttpsHost" in crypto else "FAIL",
        "binance/coinbase",
        "security",
    )
    rec(
        "SEC-SPY-HOSTS",
        "sp500-latest fetch host allowlist",
        "PASS" if "ALLOWED_HOSTS" in spy and "assertHttpsHost" in spy else "FAIL",
        "yahoo/jina",
        "security",
    )

    digest = read("js/weekly-digest.js")
    rec(
        "SEC-DIGEST-HTTPS",
        "Weekly headlines https + host allowlist",
        "PASS" if "isHttpsUrl" in digest and "ALLOWED_LINK_HOSTS" in digest else "FAIL",
        "digest renderer",
        "security",
    )
    rec(
        "SEC-TAWK-NO-STAR",
        "Tawk script does not set crossorigin=*",
        "PASS" if 'crossorigin", "*"' not in index and 'crossorigin="*"' not in index else "FAIL",
        "classic script load",
        "security",
    )
    rec(
        "SEC-TAWK-OPEN-GUARD",
        "Tawk new-window URL is regex-checked",
        "PASS" if "tawk.to/chat/" in index and "[A-Za-z0-9]+" in index else "FAIL",
        "openTawkWindow allowlist",
        "security",
    )
    rec(
        "SEC-GEO-HOSTS",
        "i18n geo-IP fetch host allowlist",
        "PASS" if "GEO_HOSTS" in i18n and "get.geojs.io" in i18n else "FAIL",
        "https + hostname check",
        "security",
    )
    rec(
        "SEC-TAWK-FALLBACK",
        "Chat has hosted-window fallback",
        "PASS" if "openTawkWindow" in index and "tawk-win" not in index else "FAIL",
        "ORB/CORS fallback",
        "security",
    )
    guard = read("js/frame-guard.js")
    missing_guard = [
        name for name in PUBLIC_HTML if 'src="js/frame-guard.js"' not in read(name)
    ]
    rec(
        "SEC-FRAME-GUARD",
        "Public pages hide themselves when framed",
        "PASS"
        if not missing_guard
        and "window.top !== window.self" in guard
        and 'setAttribute("hidden"' in guard
        else "FAIL",
        missing_guard or "frame-guard.js on every public page",
        "security",
    )
    rec(
        "SEC-TV-SANDBOX",
        "TradingView iframe cannot escape its sandbox",
        "PASS"
        if "allow-popups-to-escape-sandbox" not in index
        and "allow-forms" not in index
        and "allow-popups-to-escape-sandbox" not in spy
        and 'sandbox"' in spy
        else "FAIL",
        "no allow-forms or popup escape",
        "security",
    )
    rec(
        "SEC-JINA-SYMBOLS",
        "Jina mirror only wraps fixed Yahoo chart symbols",
        "PASS"
        if "function yahooChartBare" in index
        and 'symbol !== "SPY"' in index
        and 'symbol !== "^GSPC"' in index
        and "Proxy target not allowed" in spy
        else "FAIL",
        "yahooChartBare",
        "security",
    )
    rec(
        "SEC-CRYPTO-SYMBOLS",
        "Crypto price symbols are fixed",
        "PASS"
        if 'symbol !== "BTCUSDT"' in crypto
        and 'pair !== "BTC-USD"' in crypto
        and "Blocked symbol" in crypto
        else "FAIL",
        "BTCUSDT/ETHUSDT and BTC-USD/ETH-USD",
        "security",
    )
    rec(
        "SEC-MAILTO",
        "Optional email cannot add mailto headers",
        "PASS" if r"/^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,24}$/" in index else "FAIL",
        "strict address pattern",
        "security",
    )


def http_get(path, timeout=20):
    url = BASE.rstrip("/") + path
    last = None
    for _ in range(4):
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "TOI-SecFull/1.0", "Connection": "close"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read()
        except Exception as e:
            last = e
            time.sleep(0.4)
    raise last


def test_http():
    print("\n=== HTTP SMOKE ===")
    try:
        st, body = http_get("/")
        rec("HTTP-UP", "Local server up", "PASS" if st == 200 else "FAIL", f"HTTP {st}", "http")
    except Exception as e:
        rec("HTTP-UP", "Local server up", "FAIL", str(e), "http")
        return False
    paths = [
        "/",
        "/index.html",
        "/crypto-latest.html",
        "/sp500-latest.html",
        "/crypto-whitepapers.html",
        "/tales-whitepaper.html",
        "/wall-street-sp500-history.html",
        "/sitemap.html",
        "/404.html",
        "/js/i18n.js",
        "/js/i18n-de.js",
        "/js/contact-config.js",
        "/js/frame-guard.js",
        "/robots.txt",
        "/sitemap.xml",
    ]
    for p in paths:
        try:
            st, body = http_get(p)
            rec(f"HTTP-{p}", f"GET {p}", "PASS" if st == 200 and body else "FAIL", f"HTTP {st} {len(body)}B", "http")
        except Exception as e:
            rec(f"HTTP-{p}", f"GET {p}", "FAIL", str(e), "http")
    return True


def test_browser():
    print("\n=== BROWSER UI / UX / LANG / BUTTONS ===")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        rec("BR-00", "Playwright", "SKIP", "not installed", "browser")
        return
    rec("BR-00", "Playwright", "PASS", "sync_playwright", "browser")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto(f"{BASE}/index.html?lang=en&v=lang7", wait_until="domcontentloaded", timeout=25000)
            page.wait_for_function("() => document.documentElement.getAttribute('data-toi-lang')", timeout=10000)

            rec(
                "BR-NAV",
                "Section nav links present",
                "PASS" if page.locator("nav a[data-nav-section]").count() >= 7 else "FAIL",
                str(page.locator("nav a[data-nav-section]").count()),
                "browser",
            )
            for sel, name in [
                ("#btc-card", "Bitcoin price card"),
                ("#eth-card", "Ethereum price card"),
                ("#spy-card", "SPY price card"),
                ("#chat-fab", "Live chat FAB"),
                ("#btc-copy-btn", "Copy BTC address"),
                ("#toi-lang-switch", "Language switcher"),
            ]:
                vis = page.locator(sel).count() > 0 and page.locator(sel).first.is_visible()
                rec(f"BR-CTL-{sel}", name, "PASS" if vis else "FAIL", sel, "browser")

            page.locator("#chat-fab").click()
            rec(
                "BR-CHAT-OPEN",
                "Chat panel opens",
                "PASS" if page.locator("#chat-panel").get_attribute("hidden") is None else "FAIL",
                "panel",
                "browser",
            )
            page.locator("#chat-close").click()
            rec(
                "BR-CHAT-CLOSE",
                "Chat panel closes",
                "PASS" if page.locator("#chat-panel").get_attribute("hidden") is not None else "FAIL",
                "hidden",
                "browser",
            )

            page.locator("#btc-copy-btn").click()
            page.wait_for_timeout(200)
            copy_status = page.locator("#btc-copy-status").inner_text()
            rec(
                "BR-COPY",
                "Donation copy button works",
                "PASS" if copy_status.strip() else "WARN",
                copy_status or "empty (clipboard may be denied in headless)",
                "browser",
            )
            shown = page.locator("#btc-donation-address").inner_text().strip()
            rec("BR-BTC", "Displayed BTC address canonical", "PASS" if shown == BTC else "FAIL", shown, "browser")

            page.locator("#btc-card").click()
            page.wait_for_timeout(400)
            rec(
                "BR-CHART",
                "Bitcoin chart modal opens",
                "PASS" if page.locator("#chart-modal").count() and not page.locator("#chart-modal").get_attribute("hidden") else "FAIL",
                "modal",
                "browser",
            )
            page.keyboard.press("Escape")
            page.wait_for_timeout(200)

            for lang, needle in [
                ("de", "Geschichten eines jungen Investors"),
                ("fr", "jeune investisseur"),
                ("ro", "tânăr investitor"),
                ("es", "Relatos"),
                ("ja", "若き"),
                ("ko", "젊은"),
            ]:
                page.goto(f"{BASE}/index.html?lang={lang}&v=lang7", wait_until="domcontentloaded", timeout=25000)
                page.wait_for_function(
                    f"() => document.documentElement.getAttribute('data-toi-lang') === '{lang}'",
                    timeout=10000,
                )
                brand = page.locator(".brand-title").inner_text()
                donate = page.locator('nav a[href="#donations"]').inner_text()
                rec(
                    f"BR-LANG-{lang}",
                    f"Home language {lang}",
                    "PASS" if needle.lower() in brand.lower() else "FAIL",
                    f"brand={brand!r} donate={donate!r}",
                    "browser",
                )

            page.set_viewport_size({"width": 390, "height": 844})
            page.goto(f"{BASE}/index.html?lang=de&v=lang7", wait_until="domcontentloaded", timeout=25000)
            page.wait_for_function(
                "() => document.documentElement.getAttribute('data-toi-lang') === 'de'",
                timeout=10000,
            )
            box = page.locator("#toi-lang-switch").bounding_box()
            overflow = not box or box["x"] < 0 or box["x"] + box["width"] > 392
            rec("BR-MOBILE-LANG", "Mobile language bar in bounds", "PASS" if box and not overflow else "FAIL", str(box), "browser")
            rec(
                "BR-MOBILE-CHAT",
                "Mobile chat FAB visible",
                "PASS" if page.locator("#chat-fab").is_visible() else "FAIL",
                "fab",
                "browser",
            )

            page.goto(f"{BASE}/crypto-latest.html?lang=fr&v=lang7", wait_until="domcontentloaded", timeout=25000)
            page.wait_for_function(
                "() => document.documentElement.getAttribute('data-toi-lang') === 'fr'",
                timeout=10000,
            )
            rec(
                "BR-SUB-FR",
                "Crypto hub French title",
                "PASS" if "actualité" in page.title().lower() or "actualité" in page.locator("h1").inner_text().lower() else "FAIL",
                page.title(),
                "browser",
            )

            desk = browser.new_page(viewport={"width": 1280, "height": 900})
            desk.goto(f"{BASE}/index.html?lang=en&v=lang7", wait_until="domcontentloaded", timeout=25000)
            desk.wait_for_timeout(300)
            top_hidden = desk.evaluate("() => document.documentElement.hasAttribute('hidden')")
            rec(
                "BR-FRAME-TOP",
                "Normal visit is not hidden",
                "PASS" if top_hidden is False else "FAIL",
                str(top_hidden),
                "browser",
            )
            desk.locator("#spy-card").click()
            desk.wait_for_timeout(600)
            sandbox = desk.locator("#tv_spy_frame").get_attribute("sandbox") or ""
            rec(
                "BR-TV-SANDBOX",
                "SPY chart iframe sandbox is tight",
                "PASS"
                if "allow-scripts" in sandbox
                and "allow-popups-to-escape-sandbox" not in sandbox
                and "allow-forms" not in sandbox
                else "FAIL",
                sandbox,
                "browser",
            )
            desk.close()

            parent = browser.new_page()
            parent.set_content(
                f'<iframe id="f" src="{BASE}/index.html?lang=en&v=lang7" style="width:900px;height:700px"></iframe>'
            )
            child = None
            for _ in range(20):
                parent.wait_for_timeout(200)
                for fr in parent.frames:
                    if "index.html" in (fr.url or ""):
                        child = fr
                        break
                if child:
                    break
            if not child:
                rec("BR-FRAME-CHILD", "Framed home page is hidden", "FAIL", "child frame missing", "browser")
            else:
                child.wait_for_load_state("domcontentloaded")
                framed_hidden = child.evaluate(
                    "() => document.documentElement.hasAttribute('hidden')"
                )
                rec(
                    "BR-FRAME-CHILD",
                    "Framed home page is hidden",
                    "PASS" if framed_hidden else "FAIL",
                    str(framed_hidden),
                    "browser",
                )
            parent.close()
            browser.close()
    except Exception as e:
        rec("BR-RUN", "Browser run", "FAIL", str(e), "browser")


def write_out(started, elapsed):
    counts = defaultdict(int)
    for r in results:
        counts[r["status"]] += 1
    payload = {
        "started": started,
        "finished": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": round(elapsed, 2),
        "base": BASE,
        "counts": dict(counts),
        "results": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nWrote {OUT}")
    print(f"PASS={counts['PASS']} FAIL={counts['FAIL']} WARN={counts['WARN']} SKIP={counts['SKIP']}")
    return counts["FAIL"]


def main():
    started = datetime.now(timezone.utc).isoformat()
    t0 = time.time()
    print(f"=== Security + full site suite ===\nBase: {BASE}\n")
    test_static_security()
    if test_http():
        test_browser()
    elapsed = time.time() - t0
    fails = write_out(started, elapsed)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
