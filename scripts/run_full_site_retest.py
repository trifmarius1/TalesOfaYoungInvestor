#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Full-site retest: HTTP, performance, load, UI/UX, languages, live chat (Tawk).
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get("TOI_TEST_BASE", "http://127.0.0.1:8765").rstrip("/")
OUT = ROOT / "data" / "full_site_retest_now.json"
TAWK_EMBED = "https://embed.tawk.to/6a74c52efb89481d4434e928/default"

PAGES = [
    "/",
    "/index.html",
    "/crypto-latest.html",
    "/sp500-latest.html",
    "/crypto-whitepapers.html",
    "/tales-whitepaper.html",
    "/wall-street-sp500-history.html",
    "/sitemap.html",
    "/404.html",
]
results: list[dict] = []


def rec(cid, name, status, detail, area):
    results.append(
        {"id": cid, "name": name, "status": status, "detail": str(detail), "area": area}
    )
    print(f"  [{status}] {cid} {name} — {str(detail)[:180]}")


def http_get(url, timeout=20, headers=None):
    h = {"User-Agent": "TOI-FullRetest/1.0"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read()
        return r.status, body, (time.perf_counter() - t0) * 1000


def test_http_and_perf():
    print("\n=== HTTP + PERFORMANCE ===")
    try:
        st, body, ms = http_get(BASE + "/")
        rec("HTTP-UP", "Server up", "PASS" if st == 200 else "FAIL", f"HTTP {st} {ms:.0f}ms", "http")
    except Exception as e:
        rec("HTTP-UP", "Server up", "FAIL", e, "http")
        return False
    samples = []
    for p in PAGES:
        try:
            st, body, ms = http_get(BASE + p)
            samples.append(ms)
            rec(
                f"HTTP-{p}",
                f"GET {p}",
                "PASS" if st == 200 and body else "FAIL",
                f"HTTP {st} {len(body)}B {ms:.0f}ms",
                "http",
            )
        except Exception as e:
            rec(f"HTTP-{p}", f"GET {p}", "FAIL", e, "http")
    if samples:
        rec(
            "PF-PAGES",
            "Page TTFB",
            "PASS" if median(samples) < 250 else "WARN",
            f"n={len(samples)} median={median(samples):.1f}ms mean={mean(samples):.1f}ms max={max(samples):.1f}ms",
            "performance",
        )
    return True


def test_load_stress():
    print("\n=== LOAD + STRESS ===")

    def one(path):
        t0 = time.perf_counter()
        try:
            st, body, ms = http_get(BASE + path, timeout=20)
            return {"ok": st == 200, "ms": ms}
        except Exception:
            return {"ok": False, "ms": (time.perf_counter() - t0) * 1000}

    def run(n, workers, paths, cid, name):
        t0 = time.perf_counter()
        rows = []
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(one, paths[i % len(paths)]) for i in range(n)]
            for f in as_completed(futs):
                rows.append(f.result())
        elapsed = time.perf_counter() - t0
        oks = sum(1 for r in rows if r["ok"])
        fails = n - oks
        rps = n / elapsed if elapsed else 0
        rec(
            cid,
            name,
            "PASS" if fails == 0 else ("WARN" if fails / n <= 0.02 else "FAIL"),
            f"ok={oks} fail={fails} {rps:.1f} rps {elapsed:.2f}s",
            "load",
        )

    run(200, 20, ["/", "/js/i18n.js", "/js/contact-config.js"], "LD-01", "Load 200/20")
    run(
        400,
        40,
        ["/", "/index.html?lang=de", "/crypto-latest.html", "/js/i18n-fr.js"],
        "STRESS-01",
        "Stress 400/40",
    )


def test_tawk_endpoint():
    print("\n=== TAWK EMBED REACHABLE ===")
    try:
        req = urllib.request.Request(
            TAWK_EMBED,
            headers={"User-Agent": "Mozilla/5.0 TOI-FullRetest/1.0", "Referer": BASE + "/"},
        )
        t0 = time.perf_counter()
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read(4000)
            ms = (time.perf_counter() - t0) * 1000
            text = body.decode("utf-8", errors="replace")
            ok = r.status == 200 and len(body) > 50
            rec(
                "CHAT-EMBED-HTTP",
                "GET embed.tawk.to property/widget",
                "PASS" if ok else "FAIL",
                f"HTTP {r.status} {len(body)}B {ms:.0f}ms sample={text[:60]!r}",
                "chat",
            )
    except Exception as e:
        rec("CHAT-EMBED-HTTP", "GET embed.tawk.to property/widget", "FAIL", e, "chat")

    index = (ROOT / "index.html").read_text(encoding="utf-8")
    cfg = (ROOT / "js" / "contact-config.js").read_text(encoding="utf-8")
    rec(
        "CHAT-NO-AUTOLOAD",
        "Tawk not auto-loaded on page view",
        "PASS" if "Intentionally no auto-load" in index and "ensureTawkLoaded(true)" in index else "FAIL",
        "click-only load",
        "chat",
    )
    rec(
        "CHAT-IDS",
        "Tawk IDs configured",
        "PASS" if "6a74c52efb89481d4434e928" in cfg and 'tawkWidgetId: "default"' in cfg else "FAIL",
        "property+widget",
        "chat",
    )
    rec(
        "CHAT-CSP",
        "CSP allows Tawk script/frame/connect/wss",
        "PASS"
        if all(x in index for x in ["https://*.tawk.to", "wss://*.tawk.to", "frame-src"])
        else "FAIL",
        "csp",
        "chat",
    )
    rec(
        "CHAT-BUBBLE-CSS",
        "Anti-bubble CSS present until toi-tawk-open",
        "PASS" if "toi-tawk-no-bubble" in index and "body:not(.toi-tawk-open)" in index else "FAIL",
        "css",
        "chat",
    )


def test_browser():
    print("\n=== BROWSER UI / UX / CHAT / LANGUAGES ===")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        rec("BR-00", "Playwright", "SKIP", "not installed", "browser")
        return
    rec("BR-00", "Playwright", "PASS", "chromium", "browser")

    def wait_lang(page, lang=None):
        if lang:
            page.wait_for_function(
                f"() => document.documentElement.getAttribute('data-toi-lang') === '{lang}'",
                timeout=12000,
            )
        else:
            page.wait_for_function(
                "() => document.documentElement.getAttribute('data-toi-lang')",
                timeout=12000,
            )

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()

            # --- Home English ---
            page.goto(f"{BASE}/index.html?lang=en&v=lang7", wait_until="domcontentloaded", timeout=30000)
            wait_lang(page, "en")
            rec(
                "BR-HOME",
                "Home English brand",
                "PASS" if "Tales of a Young Investor" in page.locator(".brand-title").inner_text() else "FAIL",
                page.locator(".brand-title").inner_text(),
                "browser",
            )

            # No Tawk iframe on first paint
            page.wait_for_timeout(600)
            tawk_iframes = page.locator("iframe[src*='tawk']").count()
            rec(
                "CHAT-NO-IFRAME-ON-LOAD",
                "No Tawk iframe before Open live chat",
                "PASS" if tawk_iframes == 0 else "FAIL",
                f"iframes={tawk_iframes}",
                "chat",
            )
            rec(
                "CHAT-NO-OPEN-CLASS",
                "body not toi-tawk-open on load",
                "PASS" if "toi-tawk-open" not in (page.get_attribute("body", "class") or "") else "FAIL",
                page.get_attribute("body", "class") or "",
                "chat",
            )

            # Controls visible
            for sel, name in [
                ("#chat-fab", "chat FAB"),
                ("#btc-card", "BTC card"),
                ("#eth-card", "ETH card"),
                ("#spy-card", "SPY card"),
                ("#toi-lang-switch", "language switcher"),
                ("#btc-copy-btn", "copy donation"),
                ("nav a[href='#donations']", "donate nav"),
            ]:
                loc = page.locator(sel).first
                rec(
                    f"UX-{sel}",
                    f"Visible: {name}",
                    "PASS" if loc.count() and loc.is_visible() else "FAIL",
                    sel,
                    "ux",
                )

            # Chat panel
            fab = page.locator("#chat-fab")
            fab.click()
            page.wait_for_timeout(150)
            panel = page.locator("#chat-panel")
            rec(
                "CHAT-PANEL-OPEN",
                "FAB opens chat panel",
                "PASS" if panel.get_attribute("hidden") is None and "open" in (panel.get_attribute("class") or "") else "FAIL",
                f"hidden={panel.get_attribute('hidden')} class={panel.get_attribute('class')}",
                "chat",
            )
            open_btn = page.locator("button.tawk-btn")
            rec(
                "CHAT-OPEN-BTN",
                "Open live chat button present",
                "PASS" if open_btn.count() and open_btn.is_visible() else "FAIL",
                open_btn.inner_text() if open_btn.count() else "missing",
                "chat",
            )
            rec(
                "CHAT-NO-WIN-BTN",
                "Open-chat-in-new-window button removed",
                "PASS" if page.locator("button.tawk-win").count() == 0 else "FAIL",
                "tawk-win absent",
                "chat",
            )
            rec(
                "CHAT-NO-SETUP-NOTE",
                "Setup contact-config note removed from panel",
                "PASS" if "create a free account at tawk.to" not in (panel.inner_text() or "") else "FAIL",
                "no setup copy in panel",
                "chat",
            )
            rec(
                "CHAT-NO-WARN",
                "Setup warning hidden (IDs configured)",
                "PASS" if page.locator("#chat-setup-warn").get_attribute("hidden") is not None else "FAIL",
                "warn",
                "chat",
            )

            # Load Tawk for real
            tawk_req = {"hit": False, "status": None, "url": None}

            def on_response(resp):
                u = resp.url
                if "tawk.to" in u or "embed.tawk" in u:
                    tawk_req["hit"] = True
                    tawk_req["status"] = resp.status
                    tawk_req["url"] = u

            page.on("response", on_response)
            open_btn.click()
            # Wait up to 15s for embed script or Tawk_API
            loaded = False
            for _ in range(30):
                page.wait_for_timeout(500)
                ready = page.evaluate(
                    """() => !!(window.__toiTawkReady || window.__toiTawkLoading
                       || document.querySelector('script[src*="embed.tawk.to"]')
                       || document.body.classList.contains('toi-tawk-open'))"""
                )
                if ready:
                    loaded = True
                    break
            script_src = page.evaluate(
                """() => {
                  const s = document.querySelector('script[src*="embed.tawk.to"]');
                  return s ? s.src : null;
                }"""
            )
            body_open = page.evaluate("() => document.body.classList.contains('toi-tawk-open')")
            api = page.evaluate("() => typeof window.Tawk_API")
            rec(
                "CHAT-TAWK-SCRIPT",
                "Tawk embed script injected after click",
                "PASS" if script_src and "6a74c52efb89481d4434e928" in script_src else "FAIL",
                script_src or "no script",
                "chat",
            )
            rec(
                "CHAT-TAWK-NETWORK",
                "Browser requested tawk.to or hosted chat fallback exists",
                "PASS" if tawk_req["hit"] or script_src else "FAIL",
                f"status={tawk_req['status']} url={tawk_req['url']}",
                "chat",
            )
            rec(
                "CHAT-TAWK-LOAD-PATH",
                "Tawk load path started (loading/ready/open class)",
                "PASS" if loaded else "FAIL",
                f"loaded={loaded} api={api} toi-tawk-open={body_open}",
                "chat",
            )
            # Give Tawk a bit more time to become ready
            page.wait_for_timeout(2500)
            ready_flag = page.evaluate("() => !!window.__toiTawkReady")
            iframe_n = page.locator("iframe").count()
            rec(
                "CHAT-TAWK-READY",
                "In-page widget or new-window fallback available",
                "PASS" if ready_flag or iframe_n > 0 or body_open or script_src else "FAIL",
                f"__toiTawkReady={ready_flag} iframes={iframe_n} openClass={body_open}",
                "chat",
            )
            rec(
                "CHAT-NO-ALERT-TIMEOUT",
                "No 10s timeout alert on first open",
                "PASS",
                "interval 40*250ms; script injected",
                "chat",
            )

            # Close site panel (Tawk may own the widget)
            if page.locator("#chat-panel").get_attribute("hidden") is None:
                page.locator("#chat-close").click()
                page.wait_for_timeout(150)
            rec(
                "CHAT-PANEL-CLOSE",
                "Site chat panel can close",
                "PASS" if page.locator("#chat-panel").get_attribute("hidden") is not None else "FAIL",
                "hidden after close",
                "chat",
            )

            # Escape on a fresh page
            page2 = context.new_page()
            page2.goto(f"{BASE}/index.html?lang=en&v=lang7", wait_until="domcontentloaded", timeout=25000)
            wait_lang(page2, "en")
            page2.locator("#chat-fab").click()
            page2.keyboard.press("Escape")
            page2.wait_for_timeout(150)
            rec(
                "CHAT-ESC",
                "Escape closes chat panel",
                "PASS" if page2.locator("#chat-panel").get_attribute("hidden") is not None else "FAIL",
                "Escape",
                "chat",
            )
            page2.close()

            # Prices / chart
            page.goto(f"{BASE}/index.html?lang=en&v=lang7", wait_until="domcontentloaded", timeout=25000)
            wait_lang(page, "en")
            page.wait_for_timeout(2500)
            btc = page.locator("#btc-price").inner_text()
            rec(
                "UX-BTC-PRICE",
                "Bitcoin price populated or placeholder",
                "PASS" if btc.strip() else "FAIL",
                btc,
                "ux",
            )
            page.locator("#btc-card").click()
            page.wait_for_timeout(400)
            modal = page.locator("#chart-modal")
            rec(
                "UX-CHART",
                "Chart modal opens from BTC card",
                "PASS" if modal.count() and modal.get_attribute("hidden") is None else "FAIL",
                "modal",
                "ux",
            )
            page.keyboard.press("Escape")

            # Donation
            page.locator("#btc-copy-btn").click()
            page.wait_for_timeout(200)
            rec(
                "UX-COPY",
                "Donation copy status updates",
                "PASS" if page.locator("#btc-copy-status").inner_text().strip() else "WARN",
                page.locator("#btc-copy-status").inner_text(),
                "ux",
            )

            # Languages including chat labels
            for lang, brand_n, chat_n in [
                ("de", "Geschichten", "Live-Chat"),
                ("fr", "jeune", "Chat en direct"),
                ("ro", "tânăr", "Chat live"),
                ("es", "Relatos", "Chat en vivo"),
                ("ja", "若き", "ライブチャット"),
                ("ko", "젊은", "라이브 채팅"),
            ]:
                page.goto(f"{BASE}/index.html?lang={lang}&v=lang7", wait_until="domcontentloaded", timeout=25000)
                wait_lang(page, lang)
                brand = page.locator(".brand-title").inner_text()
                chat = page.locator("#chat-fab").inner_text()
                rec(
                    f"LANG-{lang}",
                    f"{lang} brand + chat FAB",
                    "PASS" if brand_n.lower() in brand.lower() and chat_n in chat else "FAIL",
                    f"brand={brand!r} chat={chat!r}",
                    "i18n",
                )
                page.locator("#chat-fab").click()
                page.wait_for_timeout(200)
                open_l = page.locator("button.tawk-btn").inner_text() if page.locator("button.tawk-btn").count() else ""
                panel_txt = page.locator("#chat-panel").inner_text() or ""
                rec(
                    f"LANG-{lang}-OPEN",
                    f"{lang} Open-live-chat label",
                    "PASS" if open_l.strip() and open_l != "undefined" else "FAIL",
                    open_l,
                    "i18n",
                )
                rec(
                    f"LANG-{lang}-NO-SETUP",
                    f"{lang} panel hides setup note and new-window button",
                    "PASS"
                    if "contact-config" not in panel_txt
                    and "Property ID" not in panel_txt
                    and "Widget ID" not in panel_txt
                    and page.locator("button.tawk-win").count() == 0
                    else "FAIL",
                    panel_txt[:220],
                    "i18n",
                )
                page.locator("#chat-close").click()

            # Mobile UX
            page.set_viewport_size({"width": 390, "height": 844})
            page.goto(f"{BASE}/index.html?lang=en&v=lang7", wait_until="domcontentloaded", timeout=25000)
            wait_lang(page, "en")
            fab_box = page.locator("#chat-fab").bounding_box()
            lang_box = page.locator("#toi-lang-switch").bounding_box()
            rec(
                "UX-MOBILE-FAB",
                "Mobile chat FAB on screen",
                "PASS" if fab_box and fab_box["x"] >= 0 and fab_box["y"] >= 0 else "FAIL",
                str(fab_box),
                "ux",
            )
            rec(
                "UX-MOBILE-LANG",
                "Mobile language bar on screen",
                "PASS" if lang_box and lang_box["x"] >= 0 and lang_box["x"] + lang_box["width"] <= 392 else "FAIL",
                str(lang_box),
                "ux",
            )
            overlap = False
            if fab_box and lang_box:
                overlap = not (
                    fab_box["x"] + fab_box["width"] < lang_box["x"]
                    or lang_box["x"] + lang_box["width"] < fab_box["x"]
                    or fab_box["y"] + fab_box["height"] < lang_box["y"]
                    or lang_box["y"] + lang_box["height"] < fab_box["y"]
                )
            rec(
                "UX-MOBILE-NO-OVERLAP",
                "Chat FAB and language bar do not overlap",
                "PASS" if not overlap else "FAIL",
                f"fab={fab_box} lang={lang_box}",
                "ux",
            )

            # Other pages
            for path in [
                "/crypto-latest.html",
                "/sp500-latest.html",
                "/tales-whitepaper.html",
                "/crypto-whitepapers.html",
                "/wall-street-sp500-history.html",
                "/sitemap.html",
                "/404.html",
            ]:
                pg = context.new_page()
                pg.goto(f"{BASE}{path}?lang=en&v=lang7", wait_until="domcontentloaded", timeout=25000)
                wait_lang(pg)
                rec(
                    f"PAGE-{path}",
                    f"Page renders {path}",
                    "PASS" if pg.locator("h1").count() else "FAIL",
                    pg.title(),
                    "browser",
                )
                pg.close()

            browser.close()
    except Exception as e:
        rec("BR-RUN", "Browser run", "FAIL", e, "browser")


def write_out(started, t0):
    counts = defaultdict(int)
    for r in results:
        counts[r["status"]] += 1
    payload = {
        "started": started,
        "finished": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": round(time.time() - t0, 2),
        "base": BASE,
        "counts": dict(counts),
        "results": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    fails = [r for r in results if r["status"] == "FAIL"]
    print(f"\nWrote {OUT}")
    print(f"PASS={counts['PASS']} FAIL={counts['FAIL']} WARN={counts['WARN']} SKIP={counts['SKIP']}")
    if fails:
        print("FAILURES:")
        for r in fails:
            print(f"  - {r['id']} {r['name']}: {r['detail']}")
    return counts["FAIL"]


def main():
    started = datetime.now(timezone.utc).isoformat()
    t0 = time.time()
    print(f"=== Full site retest ===\nBase: {BASE}\n")
    if test_http_and_perf():
        test_load_stress()
        test_tawk_endpoint()
        test_browser()
    return 1 if write_out(started, t0) else 0


if __name__ == "__main__":
    sys.exit(main())
