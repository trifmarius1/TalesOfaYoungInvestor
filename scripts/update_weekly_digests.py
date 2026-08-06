#!/usr/bin/env python3
"""
Autonomous weekly digest updater for Tales of a Young Investor
================================================================
Runs WITHOUT AI. Fetches public market data + RSS headlines, then writes:

  data/weekly-crypto.json
  data/weekly-sp500.json
  js/weekly-crypto-data.js
  js/weekly-sp500-data.js

Usage (from project root or this folder):
  python scripts/update_weekly_digests.py

Schedule weekly on Windows with:
  scripts\\install-weekly-task.bat
"""

from __future__ import annotations

import json
import re
import ssl
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path
from typing import Any

# Project root = parent of scripts/
ROOT = Path(__file__).resolve().parent.parent
UA = "TalesOfaYoungInvestorDigest/1.0 (+https://talesofayounginvestor.com; educational bot)"
TIMEOUT = 25

# Allowlisted HTTPS RSS feeds only
CRYPTO_FEEDS = [
    ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/"),
    ("CoinTelegraph", "https://cointelegraph.com/rss"),
    ("Yahoo Crypto", "https://finance.yahoo.com/rss/topic/crypto"),
]
SP500_FEEDS = [
    ("Yahoo Markets", "https://finance.yahoo.com/news/rssindex"),
    ("Reuters Business", "https://www.reutersagency.com/feed/?taxonomy=best-topics&post_type=best"),
    ("CNBC Top News", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114"),
    ("MarketWatch Top", "https://feeds.marketwatch.com/marketwatch/topstories/"),
]

CRYPTO_KEYWORDS = re.compile(
    r"\b(bitcoin|btc|ethereum|eth|crypto|cryptocurrency|blockchain|spot etf|defi)\b",
    re.I,
)
SPX_KEYWORDS = re.compile(
    r"\b(s&p|s & p|sp500|s&p 500|wall street|stock market|equities|nasdaq|dow|fed |federal reserve|treasury|earnings)\b",
    re.I,
)


def monday_of_week(dt: datetime) -> datetime:
    d = dt.astimezone(timezone.utc).date()
    return datetime(d.year, d.month, d.day, tzinfo=timezone.utc) - timedelta(days=d.weekday())


def clip(s: str, n: int) -> str:
    s = re.sub(r"\s+", " ", (s or "").strip())
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def fetch_bytes(url: str) -> bytes:
    if not url.startswith("https://"):
        raise ValueError("Only HTTPS allowed")
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": "application/rss+xml, application/xml, text/xml, application/json, */*",
        },
        method="GET",
    )
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as resp:
        data = resp.read()
        if len(data) > 5_000_000:
            raise ValueError("Response too large")
        return data


def fetch_json(url: str) -> Any:
    return json.loads(fetch_bytes(url).decode("utf-8", errors="replace"))


def fetch_text(url: str) -> str:
    return fetch_bytes(url).decode("utf-8", errors="replace")


def binance_ticker(symbol: str) -> dict[str, float | None]:
    url = f"https://api.binance.com/api/v3/ticker/24hr?symbol={symbol}"
    d = fetch_json(url)
    return {
        "price": float(d["lastPrice"]),
        "change_pct": float(d["priceChangePercent"]),
        "high": float(d["highPrice"]),
        "low": float(d["lowPrice"]),
        "quote_volume": float(d.get("quoteVolume") or 0),
    }


def yahoo_spy() -> dict[str, float | None]:
    url = "https://query1.finance.yahoo.com/v8/finance/chart/SPY?interval=1d&range=5d"
    d = fetch_json(url)
    meta = d["chart"]["result"][0]["meta"]
    price = float(meta["regularMarketPrice"])
    prev = meta.get("chartPreviousClose") or meta.get("previousClose")
    chg = None
    if prev:
        prev = float(prev)
        if prev:
            chg = ((price - prev) / prev) * 100.0
    return {"price": price, "change_pct": chg}


def strip_html(s: str) -> str:
    s = unescape(s or "")
    s = re.sub(r"<[^>]+>", " ", s)
    return clip(s, 500)


def parse_rss(xml_text: str, source: str) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return items

    # RSS 2.0
    for item in root.findall(".//item"):
        title = strip_html((item.findtext("title") or ""))
        link = (item.findtext("link") or "").strip()
        pub = item.findtext("pubDate") or item.findtext("{http://purl.org/dc/terms/}date") or ""
        if not title or not link.startswith("https://"):
            continue
        date_s = ""
        try:
            if pub:
                date_s = parsedate_to_datetime(pub).date().isoformat()
        except Exception:
            date_s = ""
        items.append({"title": clip(title, 200), "source": source, "url": link, "date": date_s})

    # Atom
    if not items:
        ns = {"a": "http://www.w3.org/2005/Atom"}
        for entry in root.findall(".//a:entry", ns):
            title = strip_html(entry.findtext("a:title", default="", namespaces=ns) or "")
            link_el = entry.find("a:link", ns)
            link = ""
            if link_el is not None:
                link = (link_el.get("href") or "").strip()
            if not title or not link.startswith("https://"):
                continue
            updated = entry.findtext("a:updated", default="", namespaces=ns) or ""
            date_s = updated[:10] if len(updated) >= 10 else ""
            items.append({"title": clip(title, 200), "source": source, "url": link, "date": date_s})

    return items


def collect_headlines(
    feeds: list[tuple[str, str]], keyword_re: re.Pattern[str], limit: int = 6
) -> list[dict[str, str]]:
    seen: set[str] = set()
    out: list[dict[str, str]] = []
    for source, url in feeds:
        try:
            xml_text = fetch_text(url)
            for it in parse_rss(xml_text, source):
                key = it["url"].split("?")[0].lower()
                if key in seen:
                    continue
                blob = it["title"]
                # Prefer keyword matches; still allow general market items for SPX feeds
                if keyword_re.search(blob) or source.startswith("Yahoo") or source.startswith("CNBC") or source.startswith("MarketWatch") or source.startswith("Reuters"):
                    if keyword_re.search(blob) or "sp500" in source.lower() or "Markets" in source or "Business" in source or "Top" in source:
                        seen.add(key)
                        out.append(it)
                if len(out) >= limit:
                    return out
        except Exception as e:
            print(f"  [warn] feed failed {source}: {e}", file=sys.stderr)
            continue
    # If keyword filter left us short, take any remaining from successful feeds
    if len(out) < 3:
        for source, url in feeds:
            try:
                for it in parse_rss(fetch_text(url), source):
                    key = it["url"].split("?")[0].lower()
                    if key in seen:
                        continue
                    seen.add(key)
                    out.append(it)
                    if len(out) >= limit:
                        return out
            except Exception:
                continue
    return out[:limit]


def fmt_usd(n: float) -> str:
    if n >= 1000:
        return f"${n:,.0f}"
    return f"${n:,.2f}"


def fmt_pct(n: float | None) -> str:
    if n is None:
        return "n/a"
    sign = "+" if n > 0 else ""
    return f"{sign}{n:.2f}%"


def build_crypto(btc: dict, eth: dict, headlines: list[dict[str, str]], now: datetime) -> dict:
    week = monday_of_week(now).date().isoformat()
    btc_p, eth_p = btc["price"], eth["price"]
    btc_c, eth_c = btc.get("change_pct"), eth.get("change_pct")
    ratio = (eth_p / btc_p) if btc_p else 0

    def bias(chg: float | None) -> str:
        if chg is None:
            return "flat"
        if chg >= 1.5:
            return "firmly higher"
        if chg >= 0.3:
            return "slightly higher"
        if chg <= -1.5:
            return "firmly lower"
        if chg <= -0.3:
            return "slightly lower"
        return "little changed"

    summary = (
        f"Automated weekly digest for week of {week}. "
        f"Live reference (update run): Bitcoin {fmt_usd(btc_p)} ({fmt_pct(btc_c)} 24h), "
        f"Ethereum {fmt_usd(eth_p)} ({fmt_pct(eth_c)} 24h). "
        f"BTC was {bias(btc_c)} and ETH was {bias(eth_c)} over the last 24 hours at capture time. "
        f"Headlines below were pulled from public RSS feeds. "
        f"Always prefer the live price boxes on the site page for the latest print."
    )

    technical = [
        f"Bitcoin (PoW, capped supply narrative) last print {fmt_usd(btc_p)}; 24h range "
        f"{fmt_usd(btc['low'])}–{fmt_usd(btc['high'])} on Binance BTCUSDT.",
        f"Ethereum (PoS / smart-contract layer) last print {fmt_usd(eth_p)}; 24h range "
        f"{fmt_usd(eth['low'])}–{fmt_usd(eth['high'])} on Binance ETHUSDT.",
        f"ETH/BTC ratio at capture ≈ {ratio:.6f} — relative strength of ETH vs BTC for the session snapshot.",
        "On-chain and L2 activity, fees, and ETF flow stories may appear in the headline list when publishers cover them.",
    ]

    financial = [
        f"24h quote volume (Binance): BTC ≈ {fmt_usd(btc['quote_volume'])}, ETH ≈ {fmt_usd(eth['quote_volume'])} — liquidity snapshot only, not full market volume.",
        "Near-term crypto prices often react to macro (rates, USD, risk appetite) and to large-cap ETF / institutional flow headlines.",
        "Educational note: cryptocurrencies are highly volatile; this digest is not a buy/sell recommendation.",
    ]

    return {
        "version": 1,
        "topic": "crypto",
        "weekOf": week,
        "updatedAt": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "title": "Weekly Bitcoin & Ethereum digest",
        "summary": clip(summary, 1200),
        "technical": [clip(x, 400) for x in technical],
        "financial": [clip(x, 400) for x in financial],
        "headlines": headlines[:6],
        "disclaimer": (
            "Educational weekly summary generated automatically from public market APIs and RSS feeds. "
            "Not financial advice. Figures are a snapshot at script run time; verify with live prices and primary sources."
        ),
    }


def build_sp500(spy: dict, headlines: list[dict[str, str]], now: datetime) -> dict:
    week = monday_of_week(now).date().isoformat()
    price = spy["price"]
    chg = spy.get("change_pct")

    summary = (
        f"Automated weekly digest for week of {week}. "
        f"SPY (SPDR S&P 500 ETF Trust) reference price at capture: {fmt_usd(price)} "
        f"(day change vs prior close ≈ {fmt_pct(chg)}). "
        f"SPY is a common retail proxy for the S&P 500 index. "
        f"Headlines were collected from public market RSS feeds. "
        f"Use the live SPY quote and chart on the site page for the latest level."
    )

    technical = [
        f"SPY last print {fmt_usd(price)} — liquid ETF tracking the S&P 500 large-cap U.S. equity index.",
        "Index technicals investors watch: trend vs major moving averages, market breadth, sector leadership, and volatility (VIX context in news).",
        "Cap-weighted structure means mega-cap names can dominate short-term S&P 500 / SPY moves.",
    ]

    financial = [
        f"Session snapshot day move for SPY ≈ {fmt_pct(chg)} vs previous close at data capture.",
        "Financial drivers often include corporate earnings, interest-rate expectations, inflation data, and geopolitical risk headlines.",
        "Educational note: equities can fall as well as rise; this digest is not personalized investment advice.",
    ]

    return {
        "version": 1,
        "topic": "sp500",
        "weekOf": week,
        "updatedAt": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "title": "Weekly S&P 500 digest",
        "summary": clip(summary, 1200),
        "technical": [clip(x, 400) for x in technical],
        "financial": [clip(x, 400) for x in financial],
        "headlines": headlines[:6],
        "disclaimer": (
            "Educational weekly summary generated automatically from public market APIs and RSS feeds. "
            "Not financial advice. Figures are a snapshot at script run time; verify with live prices and primary sources."
        ),
    }


def write_digest(data: dict, json_path: Path, js_path: Path, js_var: str) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    js_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2)
    json_path.write_text(payload + "\n", encoding="utf-8")
    js_path.write_text(
        "/* auto-generated by scripts/update_weekly_digests.py — do not edit by hand */\n"
        f"window.{js_var} = {payload};\n",
        encoding="utf-8",
    )
    print(f"  wrote {json_path.relative_to(ROOT)}")
    print(f"  wrote {js_path.relative_to(ROOT)}")


def main() -> int:
    print("Tales of a Young Investor — autonomous weekly digest update")
    print(f"Root: {ROOT}")
    now = datetime.now(timezone.utc)

    # --- Crypto ---
    print("\n[1/4] Fetching Binance BTC/ETH tickers…")
    try:
        btc = binance_ticker("BTCUSDT")
        eth = binance_ticker("ETHUSDT")
        print(f"  BTC {btc['price']}  ETH {eth['price']}")
    except Exception as e:
        print(f"ERROR: Binance fetch failed: {e}", file=sys.stderr)
        return 1

    print("[2/4] Fetching crypto RSS headlines…")
    crypto_headlines = collect_headlines(CRYPTO_FEEDS, CRYPTO_KEYWORDS, limit=6)
    print(f"  headlines: {len(crypto_headlines)}")

    # --- S&P ---
    print("[3/4] Fetching Yahoo SPY…")
    spy = None
    try:
        spy = yahoo_spy()
        print(f"  SPY {spy['price']}")
    except Exception as e:
        print(f"  [warn] Yahoo SPY failed ({e}); writing SPY digest from headlines only")

    print("[4/4] Fetching market RSS headlines…")
    spx_headlines = collect_headlines(SP500_FEEDS, SPX_KEYWORDS, limit=6)
    print(f"  headlines: {len(spx_headlines)}")

    crypto_doc = build_crypto(btc, eth, crypto_headlines, now)
    if spy and spy.get("price"):
        spx_doc = build_sp500(spy, spx_headlines, now)
    else:
        week = monday_of_week(now).date().isoformat()
        spx_doc = {
            "version": 1,
            "topic": "sp500",
            "weekOf": week,
            "updatedAt": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "title": "Weekly S&P 500 digest",
            "summary": clip(
                f"Automated weekly digest for week of {week}. "
                "SPY price feed was temporarily unavailable at script run; see headlines from public RSS "
                "and the live SPY box on the website.",
                1200,
            ),
            "technical": [
                "S&P 500 is a cap-weighted large-cap U.S. equity index often accessed by retail investors via ETFs such as SPY.",
                "When live SPY API fails, use the site chart and price card for the current level.",
                "Watch breadth, sector leadership, and volatility in headline coverage.",
            ],
            "financial": [
                "Equity markets react to earnings, rates, inflation, and geopolitical news — see headline list.",
                "Educational note only — not investment advice.",
            ],
            "headlines": spx_headlines[:6],
            "disclaimer": (
                "Educational weekly summary generated automatically from public market APIs and RSS feeds. "
                "Not financial advice."
            ),
        }

    print("\nWriting files…")
    write_digest(
        crypto_doc,
        ROOT / "data" / "weekly-crypto.json",
        ROOT / "js" / "weekly-crypto-data.js",
        "TOI_WEEKLY_CRYPTO",
    )
    write_digest(
        spx_doc,
        ROOT / "data" / "weekly-sp500.json",
        ROOT / "js" / "weekly-sp500-data.js",
        "TOI_WEEKLY_SP500",
    )

    print("\nDone. Refresh crypto-latest.html and sp500-latest.html to see updates.")
    print("Optional: git add/commit/push if you want GitHub/Pages updated.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Interrupted", file=sys.stderr)
        raise SystemExit(130)
