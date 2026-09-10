#!/usr/bin/env python3
"""Verify GitHub master + live site have the latest Live chat changes."""
from __future__ import annotations

import re
import sys
import urllib.request

GH_INDEX = (
    "https://raw.githubusercontent.com/trifmarius1/TalesOfaYoungInvestor/master/index.html"
)
LIVE = "https://talesofayounginvestor.com"

checks: list[tuple[str, bool, str]] = []


def rec(name: str, ok: bool, detail: str = "") -> None:
    checks.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), name + (f": {detail}" if detail else ""))


def get(url: str, timeout: float = 25.0) -> tuple[int, bytes]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "YoungInvestor-DeployCheck/1.0",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.read()


def main() -> int:
    # GitHub index
    st, body = get(GH_INDEX)
    gh = body.decode("utf-8", "replace")
    rec("GitHub index.html HTTP", st == 200, f"status={st} size={len(body)}")
    for needle in [
        "toi-tawk-no-bubble",
        "ensureTawkLoaded",
        "maximizeTawkChat",
        "hideTawkBubble",
        "Open live chat",
        "Intentionally no auto-load of embed.tawk.to",
    ]:
        rec(f"GitHub has {needle}", needle in gh)
    for bad in ["chat-composer", "tawk-chat-close", "paper-plane", "chat-send-btn"]:
        rec(f"GitHub absent {bad}", bad not in gh)

    # Live paths
    paths = [
        "/",
        "/index.html",
        "/js/contact-config.js",
        "/crypto-latest.html",
        "/sp500-latest.html",
        "/crypto-whitepapers.html",
        "/tales-whitepaper.html",
        "/wall-street-sp500-history.html",
        "/robots.txt",
        "/sitemap.xml",
        "/favicon.svg",
        "/Live_Chat_Regression_Test_Report.pdf",
        "/scripts/HOW-TO-LIVE-CHAT.txt",
    ]
    live_html = ""
    for p in paths:
        try:
            st, body = get(LIVE + p)
            ok = st == 200 and len(body) > 40
            rec(f"Live {p}", ok, f"status={st} bytes={len(body)}")
            if p in ("/", "/index.html") and ok:
                live_html = body.decode("utf-8", "replace")
        except Exception as e:
            rec(f"Live {p}", False, str(e))

    if live_html:
        for needle in [
            "toi-tawk-no-bubble",
            "ensureTawkLoaded",
            "maximizeTawkChat",
            "hideTawkBubble",
            'id="chat-fab"',
            'id="btc-price"',
            'id="eth-price"',
            'id="spy-price"',
            'id="chart-modal"',
            "Intentionally no auto-load of embed.tawk.to",
        ]:
            rec(f"Live index has {needle}", needle in live_html)
        for bad in ["chat-composer", "tawk-chat-close", "paper-plane", "chat-send-btn"]:
            rec(f"Live index no {bad}", bad not in live_html)
        rec(
            "Live no static tawk script src",
            not re.search(
                r'<script[^>]+src\s*=\s*["\']https://embed\.tawk\.to/',
                live_html,
                flags=re.I,
            ),
        )
        rec(
            "Live no auto ensureTawkLoaded()",
            not re.search(r"ensureTawkLoaded\s*\(\s*\)\s*;", live_html),
        )

    # contact config
    try:
        st, body = get(LIVE + "/js/contact-config.js")
        text = body.decode("utf-8", "replace")
        rec(
            "Live contact-config Tawk IDs",
            "6a74c52efb89481d4434e928" in text and 'tawkWidgetId: "default"' in text,
            "property+widget present" if "6a74c52efb89481d4434e928" in text else "missing",
        )
        rec("Live contact-config no password", "password" not in text.lower())
    except Exception as e:
        rec("Live contact-config", False, str(e))

    # GitHub vs live markers
    markers = [
        "toi-tawk-no-bubble",
        "ensureTawkLoaded",
        "Intentionally no auto-load of embed.tawk.to",
        "hideTawkBubble",
    ]
    if live_html:
        match = all((m in gh) and (m in live_html) for m in markers)
        rec("Live matches GitHub chat markers", match)

    fails = [c for c in checks if not c[1]]
    print("---")
    print(
        f"TOTAL={len(checks)} PASS={sum(1 for c in checks if c[1])} FAIL={len(fails)}"
    )
    if fails:
        print("FAILURES:")
        for name, _, detail in fails:
            print(f"  - {name}: {detail}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
