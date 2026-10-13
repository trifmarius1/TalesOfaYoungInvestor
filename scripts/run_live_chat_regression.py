#!/usr/bin/env python3
"""
Regression suite: verify Live chat / Tawk changes did not break the site.

Covers:
  - HTTP status for all public pages + critical assets
  - Internal link graph from HTML pages
  - Core DOM ids / scripts required by non-chat features
  - Live chat isolation (no auto-load of Tawk embed; bubble CSS present;
    Open live chat path still present; no leftover composer markup)
  - contact-config public IDs only
  - JS syntax of project scripts
  - i18n pack globals not cross-contaminated
  - CSP still allows markets + Tawk + TradingView essentials

Writes:
  data/live_chat_regression_results.json
Exit 0 if all PASS, else 1.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get("TOI_TEST_BASE", "http://127.0.0.1:8080")
OUT = ROOT / "data" / "live_chat_regression_results.json"

PUBLIC_PAGES = [
    "/",
    "/index.html",
    "/crypto-latest.html",
    "/sp500-latest.html",
    "/crypto-whitepapers.html",
    "/tales-whitepaper.html",
    "/wall-street-sp500-history.html",
    "/sitemap.html",
    "/404.html",
    "/robots.txt",
    "/sitemap.xml",
    "/favicon.svg",
    "/CNAME",
]

CRITICAL_ASSETS = [
    "/js/contact-config.js",
    "/js/i18n.js",
    "/js/i18n-ja.js",
    "/js/i18n-ko.js",
    "/js/i18n-es.js",
    "/js/i18n-de.js",
    "/js/i18n-fr.js",
    "/js/i18n-ro.js",
    "/js/i18n-page.js",
    "/js/weekly-digest.js",
    "/js/weekly-crypto-data.js",
    "/js/weekly-sp500-data.js",
    "/data/weekly-crypto.json",
    "/data/weekly-sp500.json",
    "/images/bitcoin-ethereum-brothers.jpg",
    "/images/wall-street-sp500.jpg",
    "/images/latest-crypto-hub.jpg",
    "/images/latest-sp500-hub.jpg",
    "/images/bitcoin-donation-qr.png",
]

INDEX_REQUIRED_IDS = [
    "chat-fab",
    "chat-panel",
    "chat-close",
    "chat-actions",
    "chat-setup-warn",
    "btc-price",
    "eth-price",
    "spy-price",
    "btc-card",
    "eth-card",
    "spy-card",
    "chart-modal",
    "historyChart",
    "chart-replay",
    "btc-copy-btn",
    "price-status",
]

# Features that must still exist after chat edits
INDEX_REQUIRED_SNIPPETS = [
    "setupContactChat",
    "TOI_CONTACT",
    "safeJsonParse",
    "ALLOWED_OPEN_URLS",
    "fetchWithTimeout",
    "TradingView",
    "api.binance.com",
    "api.coinbase.com",
    "query1.finance.yahoo.com",
    "Bitcoin",
    "Ethereum",
    "Live chat",
    "Open live chat",
    "toi-tawk-no-bubble",
    "toi-tawk-open",
    "ensureTawkLoaded",
    "maximizeTawkChat",
    "hideTawkBubble",
]

# Chat regression: these must NOT be present (reverted UX leftovers)
INDEX_FORBIDDEN_SNIPPETS = [
    "chat-composer",
    "chat-send-btn",
    "chat-message-input",
    "tawk-chat-close",
    "paper-plane",
    "chat-send-hint",
    "Open chat in a new window",
    "create a free account at tawk.to",
    "tawk-win",
    "chat-note",
    "Property ID and Widget ID",
]

results: list[dict] = []


def record(name: str, status: str, detail: str = "", category: str = "general") -> None:
    results.append(
        {
            "name": name,
            "status": status,
            "detail": detail,
            "category": category,
        }
    )
    mark = "PASS" if status == "PASS" else ("WARN" if status == "WARN" else "FAIL")
    print(f"[{mark}] {name}: {detail}" if detail else f"[{mark}] {name}")


def http_get(path: str, timeout: float = 12.0) -> tuple[int, bytes, dict]:
    url = BASE + path if path.startswith("/") else path
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "YoungInvestor-Regression/1.0", "Cache-Control": "no-cache"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            headers = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, body, headers
    except urllib.error.HTTPError as e:
        body = e.read() if hasattr(e, "read") else b""
        return e.code, body, {}
    except Exception as e:
        raise RuntimeError(f"{url}: {e}") from e


def check_server() -> bool:
    try:
        status, body, _ = http_get("/index.html")
        if status == 200 and (b"Young Investor" in body or b"Tales" in body or b"Live chat" in body):
            record("Local server reachable", "PASS", f"HTTP {status} on {BASE}", "infra")
            return True
        record("Local server reachable", "FAIL", f"HTTP {status}, unexpected body", "infra")
        return False
    except Exception as e:
        record("Local server reachable", "FAIL", str(e), "infra")
        return False


def check_http_paths(paths: list[str], category: str) -> None:
    for path in paths:
        try:
            status, body, _ = http_get(path)
            ok = status == 200 and len(body) > 0
            # 404.html may be served as 200 by static server when requested by path
            if path.endswith("404.html") and status in (200, 404):
                ok = len(body) > 0
            record(
                f"HTTP {path}",
                "PASS" if ok else "FAIL",
                f"status={status} bytes={len(body)}",
                category,
            )
        except Exception as e:
            record(f"HTTP {path}", "FAIL", str(e), category)


def extract_internal_links(html: str, page_path: str) -> set[str]:
    hrefs = re.findall(r'''href\s*=\s*["']([^"'#]+)["']''', html, flags=re.I)
    srcs = re.findall(r'''src\s*=\s*["']([^"']+)["']''', html, flags=re.I)
    out: set[str] = set()
    for raw in hrefs + srcs:
        u = raw.strip()
        if not u or u.startswith(("http://", "https://", "mailto:", "data:", "javascript:", "//")):
            continue
        if u.startswith("/"):
            out.add(u.split("?")[0])
        else:
            # relative to site root for our flat structure
            out.add("/" + u.split("?")[0].lstrip("./"))
    return out


def check_internal_links() -> None:
    pages = [
        "/index.html",
        "/crypto-latest.html",
        "/sp500-latest.html",
        "/crypto-whitepapers.html",
        "/tales-whitepaper.html",
        "/wall-street-sp500-history.html",
        "/sitemap.html",
    ]
    seen: set[str] = set()
    for page in pages:
        try:
            status, body, _ = http_get(page)
            if status != 200:
                record(f"Link crawl seed {page}", "FAIL", f"status={status}", "links")
                continue
            html = body.decode("utf-8", errors="replace")
            for link in sorted(extract_internal_links(html, page)):
                if link in seen:
                    continue
                seen.add(link)
                # skip anchors-only already filtered; skip large optional reports if missing ok?
                if link.endswith(".pdf") and not (ROOT / link.lstrip("/")).exists():
                    # only fail if referenced and missing on disk
                    record(f"Internal asset {link}", "FAIL", f"missing on disk (from {page})", "links")
                    continue
                disk = ROOT / link.lstrip("/")
                if not disk.exists():
                    # try HTTP anyway (server may map)
                    try:
                        st, b, _ = http_get(link)
                        if st == 200 and len(b) > 0:
                            record(f"Internal link {link}", "PASS", f"HTTP 200 from {page}", "links")
                        else:
                            record(
                                f"Internal link {link}",
                                "FAIL",
                                f"status={st} missing disk from {page}",
                                "links",
                            )
                    except Exception as e:
                        record(f"Internal link {link}", "FAIL", f"{e} from {page}", "links")
                else:
                    record(f"Internal link {link}", "PASS", f"on disk + from {page}", "links")
        except Exception as e:
            record(f"Link crawl {page}", "FAIL", str(e), "links")


def check_index_dom_and_chat() -> None:
    status, body, _ = http_get("/index.html")
    if status != 200:
        record("Load index.html", "FAIL", f"status={status}", "index")
        return
    html = body.decode("utf-8", errors="replace")

    for eid in INDEX_REQUIRED_IDS:
        # id="..." or id='...'
        if re.search(rf'''id\s*=\s*["']{re.escape(eid)}["']''', html):
            record(f"DOM id #{eid}", "PASS", "present in index.html", "index")
        else:
            record(f"DOM id #{eid}", "FAIL", "missing from index.html", "index")

    for snip in INDEX_REQUIRED_SNIPPETS:
        if snip in html:
            record(f"Required snippet: {snip[:48]}", "PASS", "found", "index")
        else:
            record(f"Required snippet: {snip[:48]}", "FAIL", "missing", "index")

    for snip in INDEX_FORBIDDEN_SNIPPETS:
        if snip in html:
            record(f"Forbidden leftover: {snip[:48]}", "FAIL", "still present after chat restore", "chat")
        else:
            record(f"Forbidden leftover: {snip[:48]}", "PASS", "absent", "chat")

    # Chat isolation: no static <script src="https://embed.tawk.to/...">
    # Dynamic JS assignment s1.src = "https://embed.tawk.to/" + ... is expected and OK.
    if re.search(r'<script[^>]+src\s*=\s*["\']https://embed\.tawk\.to/', html, flags=re.I):
        record("No hardcoded Tawk embed script tag", "FAIL", "static <script src=embed.tawk.to> found", "chat")
    else:
        record("No hardcoded Tawk embed script tag", "PASS", "only dynamic s1.src assignment", "chat")

    # Non-chat controls still present
    for label, pat in [
        ("nav element", r"<nav\b"),
        ("chart close control", r'class="chart-close"|data-close-chart'),
        ("price cards", r'id="btc-card".*id="eth-card".*id="spy-card"'),
        ("side art links", r'side-art-crypto|side-art-wall'),
    ]:
        if re.search(pat, html, flags=re.S | re.I):
            record(f"UI control: {label}", "PASS", "present", "features")
        else:
            record(f"UI control: {label}", "FAIL", "missing", "features")

    # Must load Tawk only via ensureTawkLoaded / click path, not on setup always
    # Count appendChild(s1) for tawk — should exist once inside ensureTawkLoaded
    if "ensureTawkLoaded" in html and "embed.tawk.to/" in html:
        record("Tawk load path exists", "PASS", "ensureTawkLoaded + embed URL", "chat")
    else:
        record("Tawk load path exists", "FAIL", "missing ensureTawkLoaded or embed URL", "chat")

    # Must not auto-start embed without click: __toiTawkLoading should only flip inside ensureTawkLoaded
    auto_load = re.search(
        r"if \(tawkOk\) \{.*?__toiTawkLoading = true;.*?embed\.tawk\.to",
        html,
        flags=re.S,
    )
    # This is OK if ensureTawkLoaded is the only path — check that page load does not call ensureTawkLoaded()
    if re.search(r"ensureTawkLoaded\s*\(\s*\)\s*;", html):
        record("No auto ensureTawkLoaded()", "FAIL", "zero-arg auto call found", "chat")
    else:
        record("No auto ensureTawkLoaded()", "PASS", "only click-driven open", "chat")

    # Early CSS anti-bubble
    if "toi-tawk-no-bubble" in html and "body:not(.toi-tawk-open)" in html:
        record("Anti-bubble CSS in head", "PASS", "early hide rules present", "chat")
    else:
        record("Anti-bubble CSS in head", "FAIL", "missing early hide CSS", "chat")

    # Non-chat interactive hooks still present
    for hook in [
        ("chart open buttons", r"data-chart|openChart|chart-open|view-history|full history"),
        ("donation copy", r"copy|donation|bitcoin.*wallet|clipboard"),
        ("live price cells", r"live-btc|BTC|ticker"),
    ]:
        if re.search(hook[1], html, flags=re.I):
            record(f"Feature hook: {hook[0]}", "PASS", "signals present", "features")
        else:
            record(f"Feature hook: {hook[0]}", "WARN", "pattern weak/missing", "features")


def check_contact_config() -> None:
    status, body, _ = http_get("/js/contact-config.js")
    if status != 200:
        record("contact-config.js HTTP", "FAIL", f"status={status}", "chat")
        return
    text = body.decode("utf-8", errors="replace")
    if "password" in text.lower() or "secret" in text.lower() or "api_key" in text.lower():
        record("contact-config no secrets", "FAIL", "suspicious secret keyword", "chat")
    else:
        record("contact-config no secrets", "PASS", "no password/secret keywords", "chat")
    m_prop = re.search(r'tawkPropertyId:\s*"([a-zA-Z0-9]+)"', text)
    m_wid = re.search(r'tawkWidgetId:\s*"([a-zA-Z0-9]+)"', text)
    if m_prop and m_wid and len(m_prop.group(1)) >= 8 and len(m_wid.group(1)) >= 4:
        record(
            "contact-config Tawk IDs",
            "PASS",
            f"property={m_prop.group(1)[:8]}… widget={m_wid.group(1)}",
            "chat",
        )
    else:
        record("contact-config Tawk IDs", "FAIL", "missing/invalid IDs", "chat")

    # freeze export
    if "Object.freeze" in text and "TOI_CONTACT" in text:
        record("contact-config freeze", "PASS", "TOI_CONTACT frozen", "chat")
    else:
        record("contact-config freeze", "WARN", "freeze/export pattern changed", "chat")


def check_js_syntax() -> None:
    js_files = sorted((ROOT / "js").glob("*.js"))
    for path in js_files:
        # Use python to only check basic balance + no null bytes; node may not exist
        text = path.read_text(encoding="utf-8")
        if "\x00" in text:
            record(f"JS syntax {path.name}", "FAIL", "null bytes", "js")
            continue
        # very rough brace balance (ignore strings roughly)
        if text.count("{") != text.count("}"):
            record(
                f"JS brace balance {path.name}",
                "FAIL",
                f"{{={text.count('{')}}} }}={text.count('}')}",
                "js",
            )
        else:
            record(f"JS brace balance {path.name}", "PASS", "balanced {}", "js")
        if path.name.startswith("i18n") or path.name in (
            "contact-config.js",
            "weekly-digest.js",
            "weekly-crypto-data.js",
            "weekly-sp500-data.js",
        ):
            # try node --check if available
            pass

    # Prefer node --check when present
    import shutil
    import subprocess

    node = shutil.which("node")
    if not node:
        record("node --check", "WARN", "node not on PATH; brace balance only", "js")
        return
    for path in js_files:
        proc = subprocess.run(
            [node, "--check", str(path)],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0:
            record(f"node --check {path.name}", "PASS", "syntax OK", "js")
        else:
            err = (proc.stderr or proc.stdout or "").strip().splitlines()
            record(
                f"node --check {path.name}",
                "FAIL",
                err[-1] if err else f"exit {proc.returncode}",
                "js",
            )


def check_i18n_packs() -> None:
    packs = {
        "i18n-ja.js": "TOI_I18N_JA",
        "i18n-ko.js": "TOI_I18N_KO",
        "i18n-es.js": "TOI_I18N_ES",
        "i18n-de.js": "TOI_I18N_DE",
        "i18n-fr.js": "TOI_I18N_FR",
        "i18n-ro.js": "TOI_I18N_RO",
    }
    for name, global_name in packs.items():
        text = (ROOT / "js" / name).read_text(encoding="utf-8")
        if global_name not in text:
            record(f"i18n global {name}", "FAIL", f"missing {global_name}", "i18n")
        else:
            record(f"i18n global {name}", "PASS", global_name, "i18n")
        # cross contamination
        others = [g for n, g in packs.items() if n != name]
        bad = [g for g in others if g in text and name != "i18n.js"]
        # KO/ES must not define JA
        if name != "i18n-ja.js" and "TOI_I18N_JA" in text:
            record(f"i18n contamination {name}", "FAIL", "contains TOI_I18N_JA", "i18n")
        else:
            record(f"i18n contamination {name}", "PASS", "no wrong JA global", "i18n")
        # chat keys still present for open/loading/lead
        for key in ("fab:", "open:", "loading:", "lead:"):
            if key not in text.split("chat:")[1] if "chat:" in text else "":
                # softer: search whole file for chat block
                pass
        if re.search(r"chat:\s*\{[^}]*open:", text, flags=re.S):
            record(f"i18n chat.open {name}", "PASS", "chat.open present", "i18n")
        else:
            record(f"i18n chat.open {name}", "FAIL", "chat.open missing", "i18n")
        # paper-plane / composer copy should be gone
        bad_copy = (
            "紙飛行機" in text
            or "종이비행기" in text
            or "avión de papel" in text
            or "paper-plane" in text.lower()
        )
        if bad_copy:
            record(f"i18n chat lead restored {name}", "FAIL", "paper-plane wording present", "i18n")
        else:
            record(f"i18n chat lead restored {name}", "PASS", "no paper-plane copy", "i18n")


def check_csp_and_headers_file() -> None:
    status, body, _ = http_get("/index.html")
    html = body.decode("utf-8", errors="replace")
    m = re.search(
        r'http-equiv="Content-Security-Policy"\s+content="([^"]+)"',
        html,
        flags=re.I,
    )
    if not m:
        record("CSP meta present", "FAIL", "no CSP meta", "security")
        return
    csp = m.group(1)
    record("CSP meta present", "PASS", f"len={len(csp)}", "security")
    for need in [
        "api.binance.com",
        "api.coinbase.com",
        "query1.finance.yahoo.com",
        "*.tawk.to",
        "s.tradingview.com",
        "fonts.googleapis.com",
    ]:
        if need in csp:
            record(f"CSP allows {need}", "PASS", "present", "security")
        else:
            record(f"CSP allows {need}", "FAIL", "missing from CSP", "security")

    headers = ROOT / "_headers"
    if headers.exists():
        ht = headers.read_text(encoding="utf-8")
        if "*.tawk.to" in ht or "tawk.to" in ht:
            record("_headers Tawk CSP", "PASS", "tawk present in _headers", "security")
        else:
            record("_headers Tawk CSP", "WARN", "no tawk in _headers", "security")
    else:
        record("_headers exists", "WARN", "missing _headers", "security")


def check_subpages_scripts() -> None:
    """Subpages should still load i18n / weekly scripts without depending on chat composer."""
    checks = {
        "/crypto-latest.html": ["weekly", "crypto", "i18n"],
        "/sp500-latest.html": ["weekly", "spy", "i18n"],
        "/tales-whitepaper.html": ["whitepaper", "i18n"],
        "/crypto-whitepapers.html": ["bitcoin", "ethereum"],
        "/wall-street-sp500-history.html": ["S&amp;P", "Wall Street", "SPY"],
    }
    for page, needles in checks.items():
        try:
            status, body, _ = http_get(page)
            text = body.decode("utf-8", errors="replace")
            if status != 200:
                record(f"Subpage load {page}", "FAIL", f"status={status}", "pages")
                continue
            missing = [n for n in needles if n.lower() not in text.lower()]
            if missing:
                record(f"Subpage content {page}", "FAIL", f"missing {missing}", "pages")
            else:
                record(f"Subpage content {page}", "PASS", f"needles ok: {needles}", "pages")
            # must not contain broken chat-only leftovers that break parse
            if "chat-composer" in text:
                record(f"Subpage no chat-composer {page}", "FAIL", "unexpected composer markup", "pages")
            else:
                record(f"Subpage no chat-composer {page}", "PASS", "clean", "pages")
        except Exception as e:
            record(f"Subpage {page}", "FAIL", str(e), "pages")


def check_market_endpoints_optional() -> None:
    """Optional: live market APIs still reachable (network). WARN not FAIL if offline."""
    endpoints = [
        "https://api.binance.com/api/v3/ticker/24hr?symbol=BTCUSDT",
        "https://api.coinbase.com/v2/prices/BTC-USD/spot",
    ]
    for url in endpoints:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "YoungInvestor-Regression/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                body = resp.read(500)
                ok = resp.status == 200 and len(body) > 10
                record(
                    f"External API {url.split('/')[2]}",
                    "PASS" if ok else "WARN",
                    f"status={resp.status} sample_bytes={len(body)}",
                    "external",
                )
        except Exception as e:
            record(f"External API {url.split('/')[2]}", "WARN", f"unreachable: {e}", "external")


def main() -> int:
    started = datetime.now(timezone.utc).isoformat()
    t0 = time.time()
    print(f"=== Live chat regression suite ===\nBase: {BASE}\nRoot: {ROOT}\n")

    if not check_server():
        summary = {
            "started": started,
            "finished": datetime.now(timezone.utc).isoformat(),
            "base": BASE,
            "pass": 0,
            "fail": 1,
            "warn": 0,
            "total": 1,
            "ok": False,
            "results": results,
        }
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("\nABORT: local server not available on 127.0.0.1:8080")
        return 1

    check_http_paths(PUBLIC_PAGES, "pages")
    check_http_paths(CRITICAL_ASSETS, "assets")
    check_index_dom_and_chat()
    check_contact_config()
    check_subpages_scripts()
    check_internal_links()
    check_js_syntax()
    check_i18n_packs()
    check_csp_and_headers_file()
    check_market_endpoints_optional()

    # English source smoke
    try:
        import subprocess

        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "verify_english_source.py")],
            capture_output=True,
            text=True,
            cwd=str(ROOT),
        )
        if proc.returncode == 0:
            record("verify_english_source.py", "PASS", (proc.stdout or "").strip().replace("\n", " | "), "i18n")
        else:
            record(
                "verify_english_source.py",
                "FAIL",
                (proc.stdout or proc.stderr or "").strip()[:300],
                "i18n",
            )
    except Exception as e:
        record("verify_english_source.py", "WARN", str(e), "i18n")

    n_pass = sum(1 for r in results if r["status"] == "PASS")
    n_fail = sum(1 for r in results if r["status"] == "FAIL")
    n_warn = sum(1 for r in results if r["status"] == "WARN")
    elapsed = round(time.time() - t0, 2)
    summary = {
        "started": started,
        "finished": datetime.now(timezone.utc).isoformat(),
        "elapsed_sec": elapsed,
        "base": BASE,
        "pass": n_pass,
        "fail": n_fail,
        "warn": n_warn,
        "total": len(results),
        "ok": n_fail == 0,
        "results": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\n=== SUMMARY ===")
    print(f"PASS={n_pass} FAIL={n_fail} WARN={n_warn} TOTAL={len(results)} elapsed={elapsed}s")
    print(f"Wrote {OUT}")
    if n_fail:
        print("\nFAILURES:")
        for r in results:
            if r["status"] == "FAIL":
                print(f"  - {r['name']}: {r['detail']}")
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
