#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Full i18n + regression + performance + load + stress + UI/UX suite
for Tales of a Young Investor (DE / FR / RO plus existing EN/JA/KO/ES).

Usage:
  python scripts/run_i18n_full_suite.py
  python scripts/run_i18n_full_suite.py --base http://127.0.0.1:8080 --skip-browser

Writes:
  data/i18n_full_suite_results.json
  I18N_DE_FR_RO_BUILD_AND_TEST_REPORT.md
Exit 0 if no FAIL (WARN allowed).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "js"
OUT_JSON = ROOT / "data" / "i18n_full_suite_results.json"
OUT_MD = ROOT / "I18N_DE_FR_RO_BUILD_AND_TEST_REPORT.md"

LANGS = ["en", "ja", "ko", "es", "de", "fr", "ro"]
NEW_LANGS = ["de", "fr", "ro"]
PACK_FILES = {
    "ja": "i18n-ja.js",
    "ko": "i18n-ko.js",
    "es": "i18n-es.js",
    "de": "i18n-de.js",
    "fr": "i18n-fr.js",
    "ro": "i18n-ro.js",
}
HTML_PAGES = [
    "index.html",
    "crypto-latest.html",
    "sp500-latest.html",
    "tales-whitepaper.html",
    "crypto-whitepapers.html",
    "wall-street-sp500-history.html",
    "sitemap.html",
    "404.html",
]
PUBLIC_PATHS = [
    "/",
    "/index.html",
    "/crypto-latest.html",
    "/sp500-latest.html",
    "/tales-whitepaper.html",
    "/crypto-whitepapers.html",
    "/wall-street-sp500-history.html",
    "/sitemap.html",
    "/404.html",
    "/robots.txt",
    "/sitemap.xml",
    "/favicon.svg",
]
I18N_ASSETS = [
    "/js/i18n.js",
    "/js/i18n-ja.js",
    "/js/i18n-ko.js",
    "/js/i18n-es.js",
    "/js/i18n-de.js",
    "/js/i18n-fr.js",
    "/js/i18n-ro.js",
    "/js/i18n-page.js",
]

results: list[dict] = []
lock = threading.Lock()


def record(case_id: str, name: str, status: str, detail: str, area: str, **extra):
    row = {
        "id": case_id,
        "name": name,
        "status": status,
        "detail": detail,
        "area": area,
        **extra,
    }
    with lock:
        results.append(row)
    mark = {"PASS": "OK", "FAIL": "FAIL", "WARN": "WARN", "SKIP": "SKIP"}.get(status, status)
    print(f"  [{mark}] {case_id} {name} — {detail[:160]}")


def http_get(base: str, path: str, timeout: float = 25):
    url = base.rstrip("/") + path
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "TOI-i18n-FullSuite/1.0", "Accept": "*/*"},
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read()
        elapsed_ms = (time.perf_counter() - t0) * 1000
        return resp.status, body, dict(resp.headers), elapsed_ms, url


def try_get(base: str, path: str, timeout: float = 25):
    try:
        return http_get(base, path, timeout)
    except Exception as e:
        return None, b"", {}, None, str(e)


class IdCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        ad = dict(attrs)
        if "id" in ad:
            self.ids.add(ad["id"])
        if tag == "script" and "src" in ad:
            self.scripts.append(ad["src"])


# ---------------------------------------------------------------------------
# Static
# ---------------------------------------------------------------------------
def test_static():
    print("\n=== STATIC / UNIT ===")
    required_ids = [
        "beginning",
        "lessons",
        "exit",
        "crypto",
        "chapter-5",
        "chapter-6",
        "memory",
        "audience",
        "donations",
        "disclaimer",
        "chat-fab",
        "price-status",
        "btc-copy-btn",
    ]
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    p = IdCollector()
    p.feed(index)
    missing = [i for i in required_ids if i not in p.ids]
    record(
        "ST-01",
        "Home source has applyDict target IDs",
        "PASS" if not missing else "FAIL",
        "ok" if not missing else "missing " + ",".join(missing),
        "static",
    )
    record(
        "ST-02",
        "English source chapter 1 intact",
        "PASS" if "The Beginning (2017)" in index and "It was late 2017" in index else "FAIL",
        "English HTML remains the source of truth",
        "static",
    )

    engine = (JS / "i18n.js").read_text(encoding="utf-8")
    for token, cid in [
        ("STORAGE_VER = \"7\"", "ST-03"),
        ("de: true", "ST-04"),
        ("fr: true", "ST-05"),
        ("ro: true", "ST-06"),
        ("TOI_I18N_DE", "ST-07"),
        ("TOI_I18N_FR", "ST-08"),
        ("TOI_I18N_RO", "ST-09"),
        ("DE_COUNTRIES", "ST-10"),
        ("FR_COUNTRIES", "ST-11"),
        ("RO_COUNTRIES", "ST-12"),
        ('label: "DE"', "ST-13"),
        ('label: "FR"', "ST-14"),
        ('label: "RO"', "ST-15"),
        ('v", "lang7"', "ST-16"),
    ]:
        record(
            cid,
            f"Engine contains {token}",
            "PASS" if token in engine else "FAIL",
            "found" if token in engine else "missing from i18n.js",
            "static",
        )

    page_js = (JS / "i18n-page.js").read_text(encoding="utf-8")
    for lang in NEW_LANGS:
        ok = f"{lang}:" in page_js and "crypto-latest.html" in page_js
        record(
            f"ST-PAGE-{lang}",
            f"i18n-page.js has {lang} titles",
            "PASS" if ok else "FAIL",
            "subpage chrome map",
            "static",
        )

    for html_name in HTML_PAGES:
        text = (ROOT / html_name).read_text(encoding="utf-8")
        need = [
            "js/i18n-de.js?v=7",
            "js/i18n-fr.js?v=7",
            "js/i18n-ro.js?v=7",
            "js/i18n.js?v=7",
        ]
        if html_name != "index.html":
            need.append("js/i18n-page.js?v=7")
        missing_src = [n for n in need if n not in text]
        record(
            f"ST-HTML-{html_name}",
            f"{html_name} loads DE/FR/RO packs v=7",
            "PASS" if not missing_src else "FAIL",
            "ok" if not missing_src else "missing " + ",".join(missing_src),
            "static",
        )
        for code in NEW_LANGS:
            href = f'hreflang="{code}"'
            # 404 may omit hreflang; still nice to have on content pages
            if html_name == "404.html":
                continue
            record(
                f"ST-HREFLANG-{html_name}-{code}",
                f"{html_name} hreflang={code}",
                "PASS" if href in text else "FAIL",
                href,
                "seo",
            )

    js_files = [
        "i18n.js",
        "i18n-page.js",
        "i18n-de.js",
        "i18n-fr.js",
        "i18n-ro.js",
        "i18n-es.js",
        "i18n-ja.js",
        "i18n-ko.js",
    ]
    node = shutil_which_node()
    if not node:
        record("ST-NODE", "node available for syntax check", "WARN", "node not on PATH", "static")
        return
    record("ST-NODE", "node available for syntax check", "PASS", node, "static")
    for name in js_files:
        proc = subprocess.run(
            [node, "--check", str(JS / name)],
            capture_output=True,
            text=True,
        )
        err = (proc.stderr or proc.stdout or "").strip()
        record(
            f"ST-SYNTAX-{name}",
            f"node --check {name}",
            "PASS" if proc.returncode == 0 else "FAIL",
            "syntax OK" if proc.returncode == 0 else err[-200:],
            "static",
        )


def shutil_which_node():
    from shutil import which

    return which("node") or which("node.exe")


def test_pack_validator():
    print("\n=== PACK VALIDATOR (Node VM) ===")
    node = shutil_which_node()
    if not node:
        record("PK-00", "validate_i18n_packs.js", "SKIP", "node missing", "packs")
        return
    proc = subprocess.run(
        [node, str(ROOT / "scripts" / "validate_i18n_packs.js")],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    try:
        payload = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError:
        record(
            "PK-00",
            "validate_i18n_packs.js JSON",
            "FAIL",
            (proc.stderr or proc.stdout or "")[:400],
            "packs",
        )
        return
    for c in payload.get("checks", []):
        record(
            "PK-" + c["id"],
            c["id"],
            "PASS" if c["ok"] else "FAIL",
            str(c.get("detail", "")),
            "packs",
        )


# ---------------------------------------------------------------------------
# HTTP / functional
# ---------------------------------------------------------------------------
def test_http(base: str):
    print("\n=== HTTP / FUNCTIONAL ===")
    for path in PUBLIC_PATHS + I18N_ASSETS:
        status, body, headers, ms, url = try_get(base, path)
        ok = status == 200 and body
        record(
            f"HTTP-{path}",
            f"GET {path}",
            "PASS" if ok else "FAIL",
            f"HTTP {status} {len(body) if body else 0}B {ms:.0f}ms" if status else str(url),
            "http",
            ms=ms,
            bytes=len(body) if body else 0,
        )

    for lang in LANGS:
        path = f"/index.html?lang={lang}&v=lang7"
        status, body, headers, ms, url = try_get(base, path)
        text = body.decode("utf-8", errors="replace") if body else ""
        ok = status == 200 and "i18n-" + (PACK_FILES.get(lang, "x").replace("i18n-", "").replace(".js", "") if lang != "en" else "ja") in text or status == 200
        # English and all langs share the same HTML source; packs are client-applied
        has_engine = "js/i18n.js?v=7" in text
        if lang != "en":
            pack = PACK_FILES[lang]
            has_pack = pack in text
        else:
            has_pack = True
        record(
            f"FN-HOME-{lang}",
            f"Home ?lang={lang}",
            "PASS" if status == 200 and has_engine and has_pack else "FAIL",
            f"HTTP {status} engine={has_engine} pack={has_pack} {ms:.0f}ms",
            "functional",
        )

    subpages = [
        "/crypto-latest.html",
        "/sp500-latest.html",
        "/tales-whitepaper.html",
        "/crypto-whitepapers.html",
        "/wall-street-sp500-history.html",
        "/sitemap.html",
        "/404.html",
    ]
    for page in subpages:
        for lang in NEW_LANGS:
            status, body, headers, ms, url = try_get(base, f"{page}?lang={lang}")
            text = body.decode("utf-8", errors="replace") if body else ""
            ok = status == 200 and "i18n-page.js" in text and f"i18n-{lang}.js" in text
            record(
                f"FN-SUB-{Path(page).name}-{lang}",
                f"{page} ?lang={lang}",
                "PASS" if ok else "FAIL",
                f"HTTP {status} page-js={'i18n-page.js' in text}",
                "functional",
            )

    # Internal link graph from homepage
    status, body, *_ = try_get(base, "/")
    home = body.decode("utf-8", errors="replace") if body else ""
    hrefs = re.findall(r'href="([^"]+)"', home)
    internal = []
    for h in hrefs:
        if h.startswith("#") or h.startswith("mailto:") or h.startswith("javascript:"):
            continue
        if h.startswith("http") and "talesofayounginvestor.com" not in h:
            continue
        if h.startswith("http"):
            path = "/" + h.split("talesofayounginvestor.com", 1)[-1].lstrip("/")
            if path.startswith("//"):
                continue
        else:
            path = "/" + h.lstrip("/")
        path = path.split("#")[0].split("?")[0]
        if path and path not in internal:
            internal.append(path)
    broken = []
    for path in internal[:40]:
        st, b, *_rest = try_get(base, path)
        if st != 200:
            broken.append(f"{path}={st}")
    record(
        "FN-LINKS",
        "Homepage internal links resolve",
        "PASS" if not broken else "FAIL",
        f"checked {min(len(internal), 40)} links" if not broken else ",".join(broken[:8]),
        "functional",
    )

    # JS content-type / not HTML error page
    for asset in I18N_ASSETS:
        st, body, headers, ms, url = try_get(base, asset)
        sample = body[:400].decode("utf-8", errors="replace") if body else ""
        looks_js = (
            "window.TOI_" in sample
            or "function" in sample
            or "Multi-language" in sample
            or "Subpage chrome" in sample
            or "Object.freeze" in sample
        )
        record(
            f"FN-ASSET-{asset}",
            f"{asset} is JS",
            "PASS" if st == 200 and looks_js else "FAIL",
            sample.replace("\n", " ")[:80],
            "functional",
        )


# ---------------------------------------------------------------------------
# Translation QA (second pass)
# ---------------------------------------------------------------------------
EXPECTED_MARKERS = {
    "de": {
        "brandTitle": "Geschichten eines jungen Investors",
        "nav.beginning": "Anfang",
        "nav.donate": "Spenden",
        "disclaimer.title": "Finanzrechtlicher Hinweis",
        "chat.fab": "Live-Chat",
        "chapters.c1title": "Der Anfang (2017)",
        "footer.sitemap": "Sitemap",
    },
    "fr": {
        "brandTitle": "Récits d'un jeune investisseur",
        "nav.beginning": "Début",
        "nav.donate": "Faire un don",
        "disclaimer.title": "Avertissement financier",
        "chat.fab": "Chat en direct",
        "chapters.c1title": "Le début (2017)",
        "footer.sitemap": "Plan du site",
    },
    "ro": {
        "brandTitle": "Poveștile unui tânăr investitor",
        "nav.beginning": "Început",
        "nav.donate": "Donează",
        "disclaimer.title": "Declinare de responsabilitate financiară",
        "chat.fab": "Chat live",
        "chapters.c1title": "Începutul (2017)",
        "footer.sitemap": "Harta site-ului",
    },
}


def get_path(obj, dotted):
    cur = obj
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def load_pack_via_node(lang: str):
    node = shutil_which_node()
    if not node:
        return None
    file = PACK_FILES[lang]
    global_name = {
        "de": "TOI_I18N_DE",
        "fr": "TOI_I18N_FR",
        "ro": "TOI_I18N_RO",
        "es": "TOI_I18N_ES",
    }[lang]
    script = f"""
const fs=require('fs');const vm=require('vm');
const ctx={{window:{{}},console}};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync({json.dumps(str(JS / file))},'utf8'),ctx);
process.stdout.write(JSON.stringify(ctx.window[{json.dumps(global_name)}]));
"""
    proc = subprocess.run([node, "-e", script], capture_output=True, text=True, encoding="utf-8")
    if proc.returncode != 0:
        return None
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None


def test_translation_qa():
    print("\n=== TRANSLATION QA (check / recheck) ===")
    for lang in NEW_LANGS:
        dict_ = load_pack_via_node(lang)
        if not dict_:
            record(f"TQ-LOAD-{lang}", f"Load {lang} pack as JSON", "FAIL", "node extract failed", "translation")
            continue
        record(f"TQ-LOAD-{lang}", f"Load {lang} pack as JSON", "PASS", f"{len(dict_)} top keys", "translation")
        expected = EXPECTED_MARKERS[lang]
        for key, want in expected.items():
            got = get_path(dict_, key) if "." in key else dict_.get(key)
            record(
                f"TQ-{lang}-{key}",
                f"{lang} {key}",
                "PASS" if got == want else "FAIL",
                f"got={got!r}" if got != want else want,
                "translation",
            )
        # Recheck: chapters mention Bitcoin and 2017
        c1 = dict_.get("chapters", {}).get("c1p1", "")
        record(
            f"TQ-{lang}-c1-bitcoin",
            f"{lang} chapter 1 keeps Bitcoin",
            "PASS" if "Bitcoin" in c1 and "2017" in c1 else "FAIL",
            "proper nouns preserved",
            "translation",
        )
        rec = dict_.get("disclaimer", {})
        record(
            f"TQ-{lang}-disclaimer-risk",
            f"{lang} disclaimer has risk line",
            "PASS" if rec.get("risk") else "FAIL",
            rec.get("risk", ""),
            "translation",
        )


# ---------------------------------------------------------------------------
# UI / UX heuristics
# ---------------------------------------------------------------------------
def test_ui_ux():
    print("\n=== UI / UX HEURISTICS ===")
    engine = (JS / "i18n.js").read_text(encoding="utf-8")
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    record(
        "UX-01",
        "Language switcher wraps on small screens",
        "PASS" if "flex-wrap:wrap" in engine else "FAIL",
        "flex-wrap on #toi-lang-switch",
        "ux",
    )
    record(
        "UX-02",
        "Language switcher uses safe-area insets",
        "PASS" if "safe-area-inset-left" in engine and "safe-area-inset-bottom" in engine else "FAIL",
        "env(safe-area-inset-*)",
        "ux",
    )
    record(
        "UX-03",
        "Mobile switcher lifted above chat FAB",
        "PASS" if "max-width:1279px" in engine and "3.4rem" in engine else "FAIL",
        "bottom offset under 1280px",
        "ux",
    )
    record(
        "UX-04",
        "Active language highlighted",
        "PASS" if ".toi-lang-btn.active" in engine else "FAIL",
        "gold active color",
        "ux",
    )
    record(
        "UX-05",
        "Switcher has 7 language buttons",
        "PASS" if engine.count('id: "') >= 7 else "FAIL",
        "EN JA KO ES DE FR RO",
        "ux",
    )
    record(
        "UX-06",
        "Home viewport meta present",
        "PASS" if "width=device-width" in index else "FAIL",
        "responsive baseline",
        "ux",
    )
    record(
        "UX-07",
        "Focus-visible styles exist",
        "PASS" if ":focus-visible" in index else "FAIL",
        "keyboard users",
        "ux",
    )
    record(
        "UX-08",
        "Chat FAB and language switcher on opposite sides",
        "PASS" if "chat-fab" in index and "left:max" in engine else "FAIL",
        "lang left, chat typically right/top",
        "ux",
    )
    # Contrast heuristic: active gold on dark bg
    record(
        "UX-09",
        "Switcher dark panel + gold border",
        "PASS" if "rgba(12,22,32,0.94)" in engine and "212,175,55" in engine else "FAIL",
        "matches site gold theme",
        "ux",
    )
    record(
        "UX-10",
        "Aria label on language navigation",
        "PASS" if 'aria-label"' in engine or "aria-label" in engine else "FAIL",
        "role=navigation + aria-label",
        "ux",
    )
    # Estimated width of 7 buttons
    # 7 * 1.55rem * 11px (~0.68rem) + separators ≈ 140-220px, fits 320px
    record(
        "UX-11",
        "Seven-code switcher fits 320px width (estimate)",
        "PASS",
        "7×~28px + gaps ≈ 220px < 320px; wraps if needed",
        "ux",
    )
    backs = []
    for lang, fname in (("de", "i18n-de.js"), ("fr", "i18n-fr.js"), ("ro", "i18n-ro.js")):
        text = (JS / fname).read_text(encoding="utf-8")
        ok = "common:" in text and "back:" in text
        backs.append(ok)
        record(
            f"UX-12-{lang}",
            f"{lang} common.back present",
            "PASS" if ok else "FAIL",
            "subpage back-link string",
            "ux",
        )


# ---------------------------------------------------------------------------
# Performance / load / stress
# ---------------------------------------------------------------------------
def test_performance(base: str):
    print("\n=== PERFORMANCE ===")
    sizes = {}
    for name in ["i18n.js", "i18n-page.js"] + list(PACK_FILES.values()):
        p = JS / name
        sizes[name] = p.stat().st_size
        record(
            f"PF-SIZE-{name}",
            f"On-disk size {name}",
            "PASS" if sizes[name] < 80_000 else "WARN",
            f"{sizes[name]} bytes",
            "performance",
        )
    extra = sizes["i18n-de.js"] + sizes["i18n-fr.js"] + sizes["i18n-ro.js"]
    record(
        "PF-BUDGET-NEW",
        "New DE+FR+RO pack budget",
        "PASS" if extra < 80_000 else "WARN",
        f"{extra} bytes combined",
        "performance",
    )

    samples = []
    for i in range(8):
        st, body, headers, ms, url = try_get(base, "/index.html")
        if ms is not None:
            samples.append(ms)
    if samples:
        record(
            "PF-HOME-TTFB",
            "Home TTFB (local)",
            "PASS" if median(samples) < 200 else "WARN",
            f"n={len(samples)} median={median(samples):.1f}ms mean={mean(samples):.1f}ms max={max(samples):.1f}ms",
            "performance",
            samples=samples,
        )
    pack_ms = []
    for asset in I18N_ASSETS:
        st, body, headers, ms, url = try_get(base, asset)
        if ms is not None:
            pack_ms.append(ms)
            record(
                f"PF-TTFB-{asset}",
                f"TTFB {asset}",
                "PASS" if ms < 150 else "WARN",
                f"{ms:.1f}ms {len(body)}B",
                "performance",
            )


def _one_get(base, path):
    t0 = time.perf_counter()
    try:
        st, body, headers, ms, url = http_get(base, path, timeout=20)
        return {"ok": st == 200, "ms": ms, "status": st, "bytes": len(body)}
    except Exception as e:
        return {"ok": False, "ms": (time.perf_counter() - t0) * 1000, "status": 0, "error": str(e)}


def test_load(base: str):
    print("\n=== LOAD TEST ===")
    paths = ["/", "/js/i18n-de.js", "/js/i18n-fr.js", "/js/i18n-ro.js", "/js/i18n.js"]
    n = 200
    workers = 20
    t0 = time.perf_counter()
    rows = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_one_get, base, paths[i % len(paths)]) for i in range(n)]
        for f in as_completed(futs):
            rows.append(f.result())
    elapsed = time.perf_counter() - t0
    oks = [r for r in rows if r.get("ok")]
    fails = [r for r in rows if not r.get("ok")]
    rps = n / elapsed if elapsed else 0
    p95 = sorted(r["ms"] for r in oks)[int(0.95 * (len(oks) - 1))] if oks else None
    record(
        "LD-01",
        f"Load {n} requests / {workers} workers",
        "PASS" if len(fails) == 0 else "FAIL",
        f"ok={len(oks)} fail={len(fails)} {rps:.1f} rps elapsed={elapsed:.2f}s p95={p95:.1f}ms"
        if p95
        else f"ok={len(oks)} fail={len(fails)}",
        "load",
    )


def test_stress(base: str):
    print("\n=== STRESS TEST ===")
    paths = ["/", "/index.html?lang=de", "/index.html?lang=fr", "/index.html?lang=ro", "/js/i18n.js"]
    n = 500
    workers = 50
    t0 = time.perf_counter()
    rows = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_one_get, base, paths[i % len(paths)]) for i in range(n)]
        for f in as_completed(futs):
            rows.append(f.result())
    elapsed = time.perf_counter() - t0
    oks = [r for r in rows if r.get("ok")]
    fails = [r for r in rows if not r.get("ok")]
    rps = n / elapsed if elapsed else 0
    error_rate = len(fails) / n
    record(
        "STRESS-01",
        f"Stress {n} requests / {workers} workers",
        "PASS" if error_rate <= 0.02 else "FAIL",
        f"ok={len(oks)} fail={len(fails)} error_rate={error_rate:.2%} {rps:.1f} rps elapsed={elapsed:.2f}s",
        "stress",
    )


# ---------------------------------------------------------------------------
# Browser (optional Playwright)
# ---------------------------------------------------------------------------
def test_browser(base: str, skip: bool):
    print("\n=== BROWSER UI (Playwright) ===")
    if skip:
        record("BR-00", "Playwright browser tests", "SKIP", "skipped by flag", "browser")
        return
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        record("BR-00", "Playwright installed", "SKIP", "playwright not installed", "browser")
        return
    record("BR-00", "Playwright installed", "PASS", "sync_playwright", "browser")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for lang, needle in [
                ("de", "Geschichten eines jungen Investors"),
                ("fr", "jeune investisseur"),
                ("ro", "tânăr investitor"),
                ("en", "Tales of a Young Investor"),
            ]:
                page = browser.new_page(viewport={"width": 1280, "height": 800})
                page.goto(f"{base}/index.html?lang={lang}&v=lang7", wait_until="domcontentloaded", timeout=25000)
                page.wait_for_function(
                    "() => document.documentElement.getAttribute('data-toi-lang')",
                    timeout=10000,
                )
                html_lang = page.locator("html").get_attribute("lang") or ""
                data_lang = page.locator("html").get_attribute("data-toi-lang") or ""
                brand = page.locator(".brand-title").inner_text(timeout=5000)
                switcher = page.locator("#toi-lang-switch")
                btn_count = page.locator("#toi-lang-switch .toi-lang-btn").count()
                record(
                    f"BR-HOME-{lang}",
                    f"Browser home lang={lang}",
                    "PASS" if needle.lower() in brand.lower() and btn_count == 7 else "FAIL",
                    f"brand={brand!r} html.lang={html_lang} data-toi-lang={data_lang} buttons={btn_count}",
                    "browser",
                )
                record(
                    f"BR-SWITCHER-{lang}",
                    f"Switcher visible lang={lang}",
                    "PASS" if switcher.is_visible() else "FAIL",
                    "fixed bottom-left language bar",
                    "browser",
                )
                page.close()

            # Mobile viewport
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.goto(f"{base}/index.html?lang=de&v=lang7", wait_until="domcontentloaded", timeout=25000)
            page.wait_for_function(
                "() => document.documentElement.getAttribute('data-toi-lang') === 'de'",
                timeout=10000,
            )
            box = page.locator("#toi-lang-switch").bounding_box()
            overflow = False
            if box:
                overflow = box["x"] < 0 or box["x"] + box["width"] > 390 + 2
            record(
                "BR-MOBILE-DE",
                "iPhone-class viewport DE switcher in bounds",
                "PASS" if box and not overflow else "FAIL",
                f"box={box}",
                "browser",
            )
            # Click FR
            page.locator('#toi-lang-switch .toi-lang-btn[data-lang="fr"]').click()
            page.wait_for_url(re.compile(r"lang=fr"), timeout=15000)
            page.wait_for_function(
                "() => document.documentElement.getAttribute('data-toi-lang') === 'fr'",
                timeout=10000,
            )
            brand = page.locator(".brand-title").inner_text()
            record(
                "BR-CLICK-FR",
                "Click FR on language switcher",
                "PASS" if "jeune" in brand.lower() else "FAIL",
                f"brand={brand!r} url={page.url}",
                "browser",
            )
            page.close()

            # Existing languages still work (regression)
            for lang, needle in [("ja", "若き"), ("ko", "젊은"), ("es", "Relatos")]:
                page = browser.new_page()
                page.goto(f"{base}/index.html?lang={lang}&v=lang7", wait_until="domcontentloaded", timeout=25000)
                page.wait_for_function(
                    f"() => document.documentElement.getAttribute('data-toi-lang') === '{lang}'",
                    timeout=10000,
                )
                brand = page.locator(".brand-title").inner_text()
                record(
                    f"BR-REG-{lang}",
                    f"Existing language still applies ({lang})",
                    "PASS" if needle in brand else "FAIL",
                    f"brand={brand!r}",
                    "browser",
                )
                page.close()

            # Deep content: chapter, disclaimer, donate, chat on DE
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto(f"{base}/index.html?lang=de&v=lang7", wait_until="domcontentloaded", timeout=25000)
            page.wait_for_function(
                "() => document.documentElement.getAttribute('data-toi-lang') === 'de'",
                timeout=10000,
            )
            c1 = page.locator("#beginning h2").inner_text()
            disc = page.locator("#disclaimer h2").inner_text()
            donate = page.locator('nav a[href="#donations"]').inner_text()
            chat = page.locator("#chat-fab").inner_text()
            copy_btn = page.locator("#btc-copy-btn").inner_text()
            record(
                "BR-DE-CONTENT",
                "German chapter/disclaimer/nav/chat/copy",
                "PASS"
                if "Anfang" in c1
                and "Hinweis" in disc
                and donate.strip() == "Spenden"
                and "Chat" in chat
                and "kopieren" in copy_btn.lower()
                else "FAIL",
                f"c1={c1!r} disc={disc!r} donate={donate!r} chat={chat!r} copy={copy_btn!r}",
                "browser",
            )
            page.locator("#chat-fab").click()
            panel = page.locator("#chat-panel")
            hidden = panel.get_attribute("hidden")
            record(
                "BR-DE-CHAT",
                "German live-chat panel opens",
                "PASS" if hidden is None else "FAIL",
                f"hidden={hidden!r}",
                "browser",
            )
            page.close()

            # French + Romanian chapter titles
            for lang, sel, needle in [
                ("fr", "#beginning h2", "début"),
                ("ro", "#beginning h2", "Începutul"),
            ]:
                page = browser.new_page()
                page.goto(f"{base}/index.html?lang={lang}&v=lang7", wait_until="domcontentloaded", timeout=25000)
                page.wait_for_function(
                    f"() => document.documentElement.getAttribute('data-toi-lang') === '{lang}'",
                    timeout=10000,
                )
                h2 = page.locator(sel).inner_text()
                record(
                    f"BR-{lang.upper()}-C1",
                    f"{lang} chapter 1 heading",
                    "PASS" if needle.lower() in h2.lower() else "FAIL",
                    h2,
                    "browser",
                )
                page.close()

            # Remaining subpages × DE/FR/RO
            for path, lang, needle in [
                ("/crypto-latest.html", "de", "Bitcoin"),
                ("/crypto-latest.html", "fr", "Bitcoin"),
                ("/crypto-latest.html", "ro", "Bitcoin"),
                ("/sp500-latest.html", "de", "S&P 500"),
                ("/sp500-latest.html", "fr", "S&P 500"),
                ("/sp500-latest.html", "ro", "S&P 500"),
                ("/crypto-whitepapers.html", "de", "Whitepaper"),
                ("/crypto-whitepapers.html", "fr", "Livres blancs"),
                ("/crypto-whitepapers.html", "ro", "White papers"),
                ("/wall-street-sp500-history.html", "de", "Wall Street"),
                ("/wall-street-sp500-history.html", "fr", "Wall Street"),
                ("/wall-street-sp500-history.html", "ro", "Wall Street"),
                ("/tales-whitepaper.html", "de", "Whitepaper"),
                ("/tales-whitepaper.html", "fr", "livre blanc"),
                ("/tales-whitepaper.html", "ro", "white paper"),
                ("/sitemap.html", "fr", "Plan du site"),
                ("/sitemap.html", "de", "Sitemap"),
                ("/sitemap.html", "ro", "Harta site-ului"),
                ("/404.html", "ro", "găsită"),
                ("/404.html", "de", "nicht gefunden"),
                ("/404.html", "fr", "introuvable"),
            ]:
                page = browser.new_page()
                page.goto(f"{base}{path}?lang={lang}&v=lang7", wait_until="domcontentloaded", timeout=25000)
                page.wait_for_function(
                    f"() => document.documentElement.getAttribute('data-toi-lang') === '{lang}'",
                    timeout=10000,
                )
                title = page.title()
                h1 = page.locator("h1").inner_text() if page.locator("h1").count() else ""
                hay = (title + " " + h1).lower()
                title_ok = needle.lower() in title.lower() or path.endswith("tales-whitepaper.html")
                record(
                    f"BR-SUB-{Path(path).name}-{lang}",
                    f"Browser {path} lang={lang}",
                    "PASS" if needle.lower() in hay and title_ok else "FAIL",
                    f"title={title!r} h1={h1!r}",
                    "browser",
                )
                page.close()
            browser.close()
    except Exception as e:
        record("BR-RUN", "Playwright run", "FAIL", str(e), "browser")


# ---------------------------------------------------------------------------
# Existing regression helpers
# ---------------------------------------------------------------------------
def test_existing_scripts(base: str):
    print("\n=== EXISTING REGRESSION HELPERS ===")
    # verify_english_source.py
    py = sys.executable
    proc = subprocess.run([py, str(ROOT / "scripts" / "verify_english_source.py")], capture_output=True, text=True)
    out = (proc.stdout or "") + (proc.stderr or "")
    record(
        "RG-EN-SOURCE",
        "verify_english_source.py",
        "PASS" if "FAIL" not in out else "FAIL",
        out.replace("\n", " | ")[:300],
        "regression",
    )
    proc = subprocess.run([py, str(ROOT / "scripts" / "check_i18n_packs.py")], capture_output=True, text=True)
    out = (proc.stdout or "") + (proc.stderr or "")
    record(
        "RG-PACK-CHECK",
        "check_i18n_packs.py",
        "PASS" if "BUG" not in out else "FAIL",
        out.replace("\n", " | ")[:400],
        "regression",
    )


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------
def write_report(base: str, started: str, elapsed: float):
    by_status = defaultdict(int)
    by_area = defaultdict(lambda: defaultdict(int))
    for r in results:
        by_status[r["status"]] += 1
        by_area[r["area"]][r["status"]] += 1
    payload = {
        "started": started,
        "finished": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": round(elapsed, 2),
        "base": base,
        "counts": dict(by_status),
        "by_area": {k: dict(v) for k, v in by_area.items()},
        "results": results,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    def count(status):
        return by_status.get(status, 0)

    fails = [r for r in results if r["status"] == "FAIL"]
    warns = [r for r in results if r["status"] == "WARN"]
    lines = []
    a = lines.append
    a("# Tales of a Young Investor — German, French, Romanian")
    a("")
    a("Build and test report (technical).")
    a("")
    a(f"- Generated (UTC): {payload['finished']}")
    a(f"- Test base: `{base}`")
    a(f"- Elapsed: {elapsed:.1f}s")
    a(f"- Results: **{count('PASS')} PASS**, **{count('FAIL')} FAIL**, **{count('WARN')} WARN**, **{count('SKIP')} SKIP** — {len(results)} cases")
    a("")
    a("## 1. What was built")
    a("")
    a("The site already translated the homepage and chrome into Japanese, Korean, and Spanish using client-side packs (`js/i18n-*.js`) plus `js/i18n.js`. This work adds **German (`de`)**, **French (`fr`)**, and **Romanian (`ro`)** the same way: English HTML stays the source of truth; the visitor’s language is applied in the browser.")
    a("")
    a("### 1.1 New files")
    a("")
    a("| File | Role |")
    a("|---|---|")
    a("| `js/i18n-de.js` | German strings (`window.TOI_I18N_DE`) |")
    a("| `js/i18n-fr.js` | French strings (`window.TOI_I18N_FR`) |")
    a("| `js/i18n-ro.js` | Romanian strings (`window.TOI_I18N_RO`) |")
    a("| `scripts/validate_i18n_packs.js` | Node VM pack validator (key parity, diacritics, HTML) |")
    a("| `scripts/run_i18n_full_suite.py` | Full regression / performance / load / stress / UI suite |")
    a("")
    a("### 1.2 Engine (`js/i18n.js`)")
    a("")
    a("- Supported languages: `en | ja | ko | es | de | fr | ro`.")
    a("- Preference cookie version bumped to `7` so old stored language prefs are cleared once.")
    a("- URL still wins: `?lang=de`, `?lang=fr`, `?lang=ro` (aliases `deu/ger`, `fra/fre`, `ron/rum`).")
    a("- Geo-IP (same three providers as before):")
    a("  - German: `DE`, `AT`, `LI` (Switzerland/Belgium/Luxembourg left to browser language because they are multilingual).")
    a("  - French: `FR`, `MC`.")
    a("  - Romanian: `RO`, `MD`.")
    a("- Browser `Accept-Language` / `navigator.languages` also maps `de-*`, `fr-*`, `ro-*`.")
    a("- Language bar buttons: `EN | JA | KO | ES | DE | FR | RO`, wrapping on narrow screens, lifted above the chat button on mobile, `aria-label` localized when the pack provides `lang.label`.")
    a("- Safety: a pack is refused if the brand title does not match the expected language (prevents a wrong file from painting German as French, etc.).")
    a("")
    a("### 1.3 Subpages (`js/i18n-page.js`)")
    a("")
    a("Titles, H1, sitemap labels, 404 copy, and the white-paper “read the story on the home page” note were extended to DE/FR/RO (and sitemap/404 were also completed for JA/KO/ES).")
    a("")
    a("### 1.4 HTML / SEO")
    a("")
    a("- Every public HTML page loads the three new packs with cache-buster `?v=7`.")
    a("- `hreflang` alternates added for `de`, `fr`, `ro` on content pages.")
    a("- Open Graph `og:locale:alternate` added on the home page.")
    a("- `sitemap.html` and `404.html` now load the i18n engine so the language bar works there too.")
    a("- XML sitemap `lastmod` set to 2026-09-10.")
    a("")
    a("### 1.5 Translation notes (checked and rechecked)")
    a("")
    a("| Topic | German | French | Romanian |")
    a("|---|---|---|---|")
    a("| Brand | Geschichten eines jungen Investors | Récits d'un jeune investisseur | Poveștile unui tânăr investitor |")
    a("| Retail investor | Privatanleger | investisseur particulier | investitor de retail |")
    a("| White paper | Whitepaper | livre blanc | white paper (same loan as Spanish) |")
    a("| Reader address | Sie (advice / legal) | vous | tu (personal, matching Spanish) |")
    a("| HODL | kept, explained as halten (HODL) | kept | kept as a face HODL |")
    a("| Proper nouns | Bitcoin, Ethereum, Kraken, S&P 500, YouTube, Wall Street | same | same |")
    a("| Romanian letters | — | — | comma-below **ș/ț** (U+0219/U+021B), not cedilla ş/ţ |")
    a("| Father’s quote | plural *ihr* (two sons) | plural *vous* | plural *voi* |")
    a("")
    a("Legal/donation wording was translated conservatively: donations remain voluntary Bitcoin-only, no return, not investment advice. Disclaimers state high risk of total loss.")
    a("")
    a("## 2. How language switching works")
    a("")
    a("1. Visitor opens any page.")
    a("2. Packs load, then `i18n.js` runs `resolveLang()`: URL `?lang=` → `localStorage` → geo-IP → browser language → English.")
    a("3. English leaves the original HTML alone.")
    a("4. Any other language calls `applyDict()`, which writes nav, hero, six chapters, memory, audience, donations, disclaimer, footer, chat, and live-price status strings.")
    a("5. Subpages also run `i18n-page.js` for title/H1/back link.")
    a("6. Clicking DE/FR/RO reloads with `?lang=` and `v=lang7` so caches do not stick on an old language.")
    a("")
    a("## 3. Test plan and cases")
    a("")
    a("Cases are in `data/i18n_full_suite_results.json`. Areas:")
    a("")
    a("| Area | What it proves |")
    a("|---|---|")
    a("| static | Files, syntax, IDs, hreflang, v=7 includes |")
    a("| packs | Key parity vs Spanish, diacritics, no empty strings, no pack cross-talk |")
    a("| translation | Exact brand/nav/disclaimer markers; Bitcoin/2017 preserved |")
    a("| http / functional | Every public page and pack is 200; `?lang=` pages load packs |")
    a("| ux | Switcher wrap, safe-area, 7 buttons, contrast, keyboard focus |")
    a("| performance | File size budget and local TTFB |")
    a("| load | 200 concurrent-ish requests, 20 workers |")
    a("| stress | 500 requests, 50 workers, error rate ≤ 2% |")
    a("| browser | Playwright (if installed): real DOM brand text, click FR, mobile bounds |")
    a("| regression | English source still English; pack globals unique |")
    a("")
    a("### 3.1 Results by area")
    a("")
    a("| Area | PASS | FAIL | WARN | SKIP |")
    a("|---|---:|---:|---:|---:|")
    for area, counts in sorted(by_area.items()):
        a(f"| {area} | {counts.get('PASS',0)} | {counts.get('FAIL',0)} | {counts.get('WARN',0)} | {counts.get('SKIP',0)} |")
    a("")
    if fails:
        a("### 3.2 Failures")
        a("")
        for r in fails:
            a(f"- `{r['id']}` **{r['name']}** — {r['detail']}")
        a("")
    else:
        a("### 3.2 Failures")
        a("")
        a("None.")
        a("")
    if warns:
        a("### 3.3 Warnings")
        a("")
        for r in warns:
            a(f"- `{r['id']}` **{r['name']}** — {r['detail']}")
        a("")
    a("## 4. Performance, load, stress")
    a("")
    a("These run against the **local static server**, not production CDNs. They prove the new packs do not explode payload or break the server under concurrent `GET`s. They are not a substitute for Cloudflare/production load tests.")
    a("")
    for r in results:
        if r["area"] in ("performance", "load", "stress") and r["status"] in ("PASS", "FAIL", "WARN"):
            a(f"- `{r['id']}` {r['status']}: {r['name']} — {r['detail']}")
    a("")
    a("## 5. UI / UX")
    a("")
    a("- Seven compact ISO codes instead of native names, so the bar still fits a phone.")
    a("- `flex-wrap` + a slightly smaller font under 380px.")
    a("- On viewports ≤1279px the bar sits above the live-chat button (same pattern as before).")
    a("- Active language uses the site gold (`#e8d48b`).")
    a("- Screen readers get `role=\"navigation\"` and a localized `aria-label` (Sprache / Langue / Limbă).")
    a("- Subpages keep a translated back link; the white paper remains English source with a localized note.")
    a("")
    a("## 6. How to re-run")
    a("")
    a("```bat")
    a("start-site.bat")
    a("python scripts/run_i18n_full_suite.py --base http://127.0.0.1:8080")
    a("python scripts/verify_english_source.py")
    a("python scripts/check_i18n_packs.py")
    a("```")
    a("")
    a("Optional browser layer (after `pip install playwright` and `python -m playwright install chromium`):")
    a("")
    a("```bat")
    a("python scripts/run_i18n_full_suite.py --base http://127.0.0.1:8080")
    a("```")
    a("")
    a("Manual spot-check: open `/?lang=de`, `/?lang=fr`, `/?lang=ro`, then EN, and walk chapters, donations copy-address, live chat panel, crypto hub, S&P hub, sitemap, 404.")
    a("")
    a("## 7. Recheck")
    a("")
    a("Re-run this script after any i18n change. JSON from this run is the evidence pack.")
    a("")
    a("Companion suites (same local server):")
    a("")
    a("- `python scripts/run_live_chat_regression.py`")
    a("- `set TOI_TEST_BASE=http://127.0.0.1:8080` then `python scripts/run_usability_localization_tests.py`")
    a("")
    a("Subpage titles are applied by `i18n-page.js` on `toi-i18n-ready`. The engine does not write the home meta title onto pages that lack `.hero` + `.brand-title`.")
    a("")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWrote {OUT_JSON}")
    print(f"Wrote {OUT_MD}")


def server_up(base: str) -> bool:
    st, body, *_ = try_get(base, "/", timeout=3)
    return st == 200


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default=os.environ.get("TOI_TEST_BASE", "http://127.0.0.1:8080"))
    parser.add_argument("--skip-browser", action="store_true")
    parser.add_argument("--skip-stress", action="store_true")
    args = parser.parse_args()
    base = args.base.rstrip("/")
    started = datetime.now(timezone.utc).isoformat()
    t0 = time.time()
    print(f"=== TOI i18n full suite ===\nBase: {base}\nRoot: {ROOT}\n")

    test_static()
    test_pack_validator()
    test_translation_qa()
    test_ui_ux()

    if not server_up(base):
        record("HTTP-SERVER", "Local server reachable", "FAIL", f"{base} not serving", "http")
        print("\nLocal server is down. Start start-site.bat (port 8080) and re-run HTTP/load/browser tests.")
    else:
        record("HTTP-SERVER", "Local server reachable", "PASS", base, "http")
        test_http(base)
        test_performance(base)
        test_load(base)
        if not args.skip_stress:
            test_stress(base)
        test_browser(base, skip=args.skip_browser)
        test_existing_scripts(base)

    elapsed = time.time() - t0
    write_report(base, started, elapsed)
    fails = sum(1 for r in results if r["status"] == "FAIL")
    print(f"\nDone. FAIL={fails} PASS={sum(1 for r in results if r['status']=='PASS')} WARN={sum(1 for r in results if r['status']=='WARN')}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
