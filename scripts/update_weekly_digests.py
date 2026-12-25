#!/usr/bin/env python3
"""
Autonomous weekly digest updater for Tales of a Young Investor
================================================================
Runs WITHOUT AI. Uses multiple public data sources with backups.

Writes:
  data/weekly-crypto.json
  data/weekly-sp500.json
  js/weekly-crypto-data.js
  js/weekly-sp500-data.js

Backups of previous digests:
  data/backups/weekly-*-YYYYMMDD-HHMMSS.json

Usage:
  python scripts/update_weekly_digests.py
  scripts\\run-weekly-update.bat

Schedule:
  scripts\\install-weekly-task.bat
"""

from __future__ import annotations

import json
import re
import shutil
import ssl
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
UA = "TalesOfaYoungInvestorDigest/1.1 (+https://talesofayounginvestor.com; educational)"

TIMEOUT = 22
BACKUP_DIR = ROOT / "data" / "backups"

# Primary + backup RSS (HTTPS only). Order = preference.
CRYPTO_FEEDS = [
    ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/"),
    ("CoinTelegraph", "https://cointelegraph.com/rss"),
    ("Decrypt", "https://decrypt.co/feed"),
    ("Bitcoin Magazine", "https://bitcoinmagazine.com/.rss/full/"),
    ("The Block", "https://www.theblock.co/rss.xml"),
]
SP500_FEEDS = [
    ("CNBC Top News", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114"),
    ("CNBC Finance", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664"),
    ("MarketWatch Top", "https://feeds.marketwatch.com/marketwatch/topstories/"),
    ("MarketWatch Markets", "https://feeds.marketwatch.com/marketwatch/marketpulse/"),
    ("Investing.com Stocks", "https://www.investing.com/rss/news_25.rss"),
]

CRYPTO_KEYWORDS = re.compile(
    r"\b(bitcoin|btc|ethereum|eth|crypto|cryptocurrency|blockchain|spot etf|defi|token)\b",
    re.I,
)
SPX_KEYWORDS = re.compile(
    r"\b(s&p|s & p|sp500|s&p 500|spy\b|wall street|stock market|equities|nasdaq|dow |"
    r"fed |federal reserve|treasury|earnings|stocks?)\b",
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


def try_sources(
    name: str,
    loaders: list[tuple[str, Callable[[], Any]]],
) -> tuple[Any, str]:
    """Try loaders in order; return (result, source_name)."""
    errors: list[str] = []
    for src, fn in loaders:
        try:
            result = fn()
            print(f"  [ok] {name} via {src}")
            return result, src
        except Exception as e:
            msg = f"{src}: {e}"
            errors.append(msg)
            print(f"  [backup] {name} failed on {src} — {e}", file=sys.stderr)
    raise RuntimeError(f"{name}: all sources failed — " + " | ".join(errors))


# ---------- Price sources (primary + backups) ----------

def binance_ticker(symbol: str) -> dict[str, float | None]:
    url = f"https://api.binance.com/api/v3/ticker/24hr?symbol={symbol}"
    d = fetch_json(url)
    return {
        "price": float(d["lastPrice"]),
        "change_pct": float(d["priceChangePercent"]),
        "high": float(d["highPrice"]),
        "low": float(d["lowPrice"]),
        "quote_volume": float(d.get("quoteVolume") or 0),
        "source": "Binance",
    }


def coinbase_spot(product: str) -> dict[str, float | None]:
    # Spot only — no 24h range on this endpoint
    d = fetch_json(f"https://api.coinbase.com/v2/prices/{product}/spot")
    price = float(d["data"]["amount"])
    return {
        "price": price,
        "change_pct": None,
        "high": price,
        "low": price,
        "quote_volume": 0.0,
        "source": "Coinbase",
    }


def kraken_ticker(pair: str) -> dict[str, float | None]:
    # pair e.g. XBTUSD, ETHUSD
    d = fetch_json(f"https://api.kraken.com/0/public/Ticker?pair={pair}")
    if d.get("error"):
        raise RuntimeError(str(d["error"]))
    result = d["result"]
    key = next(iter(result))
    row = result[key]
    # c = last trade [price, lot], h = high today/24h, l = low, v = volume, p = vwap, o = open
    last = float(row["c"][0])
    open_p = float(row["o"])
    high = float(row["h"][1] if len(row["h"]) > 1 else row["h"][0])
    low = float(row["l"][1] if len(row["l"]) > 1 else row["l"][0])
    chg = ((last - open_p) / open_p * 100.0) if open_p else None
    vol = float(row["v"][1] if len(row["v"]) > 1 else row["v"][0])
    return {
        "price": last,
        "change_pct": chg,
        "high": high,
        "low": low,
        "quote_volume": vol * last,
        "source": "Kraken",
    }


def load_btc() -> dict[str, float | None]:
    data, _ = try_sources(
        "BTC",
        [
            ("Binance BTCUSDT", lambda: binance_ticker("BTCUSDT")),
            ("Coinbase BTC-USD", lambda: coinbase_spot("BTC-USD")),
            ("Kraken XBTUSD", lambda: kraken_ticker("XBTUSD")),
        ],
    )
    return data


def load_eth() -> dict[str, float | None]:
    data, _ = try_sources(
        "ETH",
        [
            ("Binance ETHUSDT", lambda: binance_ticker("ETHUSDT")),
            ("Coinbase ETH-USD", lambda: coinbase_spot("ETH-USD")),
            ("Kraken ETHUSD", lambda: kraken_ticker("ETHUSD")),
        ],
    )
    return data


def yahoo_spy(host: str = "query1") -> dict[str, float | None]:
    url = f"https://{host}.finance.yahoo.com/v8/finance/chart/SPY?interval=1d&range=5d"
    d = fetch_json(url)
    meta = d["chart"]["result"][0]["meta"]
    price = float(meta["regularMarketPrice"])
    prev = meta.get("chartPreviousClose") or meta.get("previousClose")
    chg = None
    if prev:
        prev_f = float(prev)
        if prev_f:
            chg = ((price - prev_f) / prev_f) * 100.0
    return {"price": price, "change_pct": chg, "source": f"Yahoo ({host})"}


def stooq_spy() -> dict[str, float | None]:
    text = fetch_text("https://stooq.com/q/l/?s=spy.us&f=sd2t2ohlcv&h&e=csv")
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    if len(lines) < 2 or lines[1].upper().startswith("N/A") or "N/D" in lines[1]:
        raise RuntimeError("Stooq empty/N/A")
    parts = lines[1].split(",")
    # Symbol,Date,Time,Open,High,Low,Close,Volume
    close = float(parts[6])
    open_p = float(parts[3])
    chg = ((close - open_p) / open_p * 100.0) if open_p else None
    return {"price": close, "change_pct": chg, "source": "Stooq"}


def load_spy() -> dict[str, float | None]:
    data, _ = try_sources(
        "SPY",
        [
            ("Yahoo query1", lambda: yahoo_spy("query1")),
            ("Yahoo query2", lambda: yahoo_spy("query2")),
            ("Stooq spy.us", stooq_spy),
        ],
    )
    return data


# ---------- RSS ----------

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

    for item in root.findall(".//item"):
        title = strip_html(item.findtext("title") or "")
        link = (item.findtext("link") or "").strip()
        pub = item.findtext("pubDate") or ""
        if not title or not link.startswith("https://"):
            continue
        date_s = ""
        try:
            if pub:
                date_s = parsedate_to_datetime(pub).date().isoformat()
        except Exception:
            date_s = ""
        items.append({"title": clip(title, 200), "source": source, "url": link, "date": date_s})

    if not items:
        ns = {"a": "http://www.w3.org/2005/Atom"}
        for entry in root.findall(".//a:entry", ns):
            title = strip_html(entry.findtext("a:title", default="", namespaces=ns) or "")
            link_el = entry.find("a:link", ns)
            link = (link_el.get("href") or "").strip() if link_el is not None else ""
            if not title or not link.startswith("https://"):
                continue
            updated = entry.findtext("a:updated", default="", namespaces=ns) or ""
            date_s = updated[:10] if len(updated) >= 10 else ""
            items.append({"title": clip(title, 200), "source": source, "url": link, "date": date_s})
    return items


def collect_headlines(
    feeds: list[tuple[str, str]],
    keyword_re: re.Pattern[str],
    limit: int = 6,
) -> tuple[list[dict[str, str]], list[str]]:
    """Return (headlines, list of successful feed names)."""
    seen: set[str] = set()
    matched: list[dict[str, str]] = []
    general: list[dict[str, str]] = []
    ok_feeds: list[str] = []

    for source, url in feeds:
        try:
            items = parse_rss(fetch_text(url), source)
            if not items:
                print(f"  [backup] empty RSS {source}", file=sys.stderr)
                continue
            ok_feeds.append(source)
            print(f"  [ok] RSS {source} ({len(items)} items)")
            for it in items:
                key = it["url"].split("?")[0].lower()
                if key in seen:
                    continue
                seen.add(key)
                if keyword_re.search(it["title"]):
                    matched.append(it)
                else:
                    general.append(it)
        except Exception as e:
            print(f"  [backup] RSS failed {source}: {e}", file=sys.stderr)

    out = matched + general
    return out[:limit], ok_feeds


def fmt_usd(n: float) -> str:
    if n >= 1000:
        return f"${n:,.0f}"
    return f"${n:,.2f}"


def fmt_pct(n: float | None) -> str:
    if n is None:
        return "n/a"
    sign = "+" if n > 0 else ""
    return f"{sign}{n:.2f}%"


def bias(chg: float | None) -> str:
    if chg is None:
        return "flat / unknown"
    if chg >= 1.5:
        return "firmly higher"
    if chg >= 0.3:
        return "slightly higher"
    if chg <= -1.5:
        return "firmly lower"
    if chg <= -0.3:
        return "slightly lower"
    return "little changed"


def build_crypto(btc: dict, eth: dict, headlines: list[dict[str, str]], now: datetime, feed_note: str) -> dict:
    week = monday_of_week(now).date().isoformat()
    btc_p, eth_p = float(btc["price"]), float(eth["price"])
    btc_c, eth_c = btc.get("change_pct"), eth.get("change_pct")
    ratio = (eth_p / btc_p) if btc_p else 0
    bsrc = btc.get("source") or "market"
    esrc = eth.get("source") or "market"

    summary = (
        f"Automated weekly digest for week of {week}. "
        f"Reference prices at script run: Bitcoin {fmt_usd(btc_p)} ({fmt_pct(btc_c)} 24h, {bsrc}), "
        f"Ethereum {fmt_usd(eth_p)} ({fmt_pct(eth_c)} 24h, {esrc}). "
        f"BTC was {bias(btc_c)}; ETH was {bias(eth_c)}. "
        f"Headlines from: {feed_note}. "
        f"Prefer live site price boxes for the absolute latest print."
    )
    technical = [
        f"Bitcoin (PoW / digital settlement narrative) {fmt_usd(btc_p)}; 24h range "
        f"{fmt_usd(float(btc['low']))}–{fmt_usd(float(btc['high']))} ({bsrc}).",
        f"Ethereum (PoS / smart contracts) {fmt_usd(eth_p)}; 24h range "
        f"{fmt_usd(float(eth['low']))}–{fmt_usd(float(eth['high']))} ({esrc}).",
        f"ETH/BTC ratio ≈ {ratio:.6f} at capture — relative ETH vs BTC snapshot.",
        "Network fees, L2 usage, and ETF-flow stories appear when covered by the headline feeds.",
    ]
    financial = [
        f"24h turnover snapshot: BTC quote vol ≈ {fmt_usd(float(btc.get('quote_volume') or 0))}, "
        f"ETH ≈ {fmt_usd(float(eth.get('quote_volume') or 0))} (exchange-specific, not global).",
        "Crypto prices often react to macro (rates, USD, risk appetite) and large-cap ETF / flow news.",
        "Educational only — cryptocurrencies are volatile; this is not a buy/sell recommendation.",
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
            "Educational weekly summary generated automatically from public market APIs and RSS feeds "
            "(with backup sources). Not financial advice. Snapshot at script run time."
        ),
    }


def build_sp500(spy: dict, headlines: list[dict[str, str]], now: datetime, feed_note: str) -> dict:
    week = monday_of_week(now).date().isoformat()
    price = float(spy["price"])
    chg = spy.get("change_pct")
    src = spy.get("source") or "market"
    summary = (
        f"Automated weekly digest for week of {week}. "
        f"SPY (S&P 500 ETF proxy) {fmt_usd(price)} (day change ≈ {fmt_pct(chg)}, {src}). "
        f"SPY tracks the S&P 500 large-cap U.S. equity index for many retail investors. "
        f"Headlines from: {feed_note}. "
        f"Use the live SPY quote/chart on the site for the latest level."
    )
    technical = [
        f"SPY last print {fmt_usd(price)} via {src} — liquid ETF linked to the S&P 500.",
        "Technicals often watched: trend vs major averages, breadth, sector leadership, volatility.",
        "Cap-weighted index: mega-cap names can dominate short-term S&P 500 / SPY moves.",
    ]
    financial = [
        f"Session snapshot day move for SPY ≈ {fmt_pct(chg)} vs prior close at capture.",
        "Drivers in headlines often include earnings, rates, inflation, and geopolitical risk.",
        "Educational only — equities can fall as well as rise; not personalized advice.",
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
            "Educational weekly summary generated automatically from public market APIs and RSS feeds "
            "(with backup sources). Not financial advice. Snapshot at script run time."
        ),
    }


def backup_existing() -> None:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    for name in ("weekly-crypto.json", "weekly-sp500.json"):
        src = ROOT / "data" / name
        if src.is_file():
            dst = BACKUP_DIR / f"{src.stem}-{stamp}{src.suffix}"
            shutil.copy2(src, dst)
            print(f"  backup → {dst.relative_to(ROOT)}")
    # Keep last 20 backups per series
    for prefix in ("weekly-crypto-", "weekly-sp500-"):
        files = sorted(BACKUP_DIR.glob(prefix + "*.json"), reverse=True)
        for old in files[20:]:
            try:
                old.unlink()
            except OSError:
                pass


def write_digest(data: dict, json_path: Path, js_path: Path, js_var: str) -> None:
    # Validate minimal schema
    assert data.get("version") == 1
    assert data.get("topic") in ("crypto", "sp500")
    assert data.get("summary")
    assert isinstance(data.get("headlines"), list)

    payload = json.dumps(data, ensure_ascii=False, indent=2)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    js_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(payload + "\n", encoding="utf-8")
    js_path.write_text(
        "/* auto-generated by scripts/update_weekly_digests.py — do not edit by hand */\n"
        f"window.{js_var} = {payload};\n",
        encoding="utf-8",
    )
    # Round-trip check
    json.loads(json_path.read_text(encoding="utf-8"))
    print(f"  wrote {json_path.relative_to(ROOT)} + {js_path.name}")


def load_previous(topic: str) -> dict | None:
    path = ROOT / "data" / f"weekly-{topic}.json"
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def main() -> int:
    print("Tales of a Young Investor — autonomous weekly digest (multi-source backups)")
    print(f"Root: {ROOT}")
    now = datetime.now(timezone.utc)

    print("\n[0] Backing up previous digests…")
    backup_existing()

    print("\n[1] BTC price (Binance → Coinbase → Kraken)…")
    try:
        btc = load_btc()
        print(f"  BTC {btc['price']} ({btc.get('source')})")
    except Exception as e:
        print(f"ERROR: all BTC sources failed: {e}", file=sys.stderr)
        prev = load_previous("crypto")
        if not prev:
            return 1
        print("  Restoring previous crypto digest (no new prices).", file=sys.stderr)
        btc = None

    print("\n[2] ETH price (Binance → Coinbase → Kraken)…")
    try:
        eth = load_eth()
        print(f"  ETH {eth['price']} ({eth.get('source')})")
    except Exception as e:
        print(f"ERROR: all ETH sources failed: {e}", file=sys.stderr)
        if btc is None:
            return 1
        eth = None

    print("\n[3] Crypto RSS (multiple feeds, first successes win)…")
    crypto_headlines, crypto_ok = collect_headlines(CRYPTO_FEEDS, CRYPTO_KEYWORDS, limit=6)
    print(f"  kept headlines: {len(crypto_headlines)} from {crypto_ok or ['(none)']}")

    print("\n[4] SPY price (Yahoo q1 → Yahoo q2 → Stooq)…")
    try:
        spy = load_spy()
        print(f"  SPY {spy['price']} ({spy.get('source')})")
    except Exception as e:
        print(f"  [warn] all SPY sources failed: {e}", file=sys.stderr)
        spy = None

    print("\n[5] Equity/market RSS (multiple feeds)…")
    spx_headlines, spx_ok = collect_headlines(SP500_FEEDS, SPX_KEYWORDS, limit=6)
    print(f"  kept headlines: {len(spx_headlines)} from {spx_ok or ['(none)']}")

    # Build crypto
    if btc is not None and eth is not None:
        feed_note = ", ".join(crypto_ok) if crypto_ok else "price APIs only (RSS unavailable)"
        if not crypto_headlines:
            prev = load_previous("crypto")
            if prev and prev.get("headlines"):
                crypto_headlines = prev["headlines"][:6]
                feed_note += "; reused prior headlines as backup"
                print("  [backup] reused previous crypto headlines")
        crypto_doc = build_crypto(btc, eth, crypto_headlines, now, feed_note)
    else:
        prev = load_previous("crypto")
        if not prev:
            print("ERROR: cannot build crypto digest", file=sys.stderr)
            return 1
        crypto_doc = prev
        crypto_doc["updatedAt"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        crypto_doc["summary"] = clip(
            "Backup mode: price APIs failed; showing previous digest content. "
            + str(prev.get("summary") or ""),
            1200,
        )
        print("  [backup] kept previous crypto digest")

    # Build SPY
    if spy is not None:
        feed_note = ", ".join(spx_ok) if spx_ok else "price APIs only (RSS unavailable)"
        if not spx_headlines:
            prev = load_previous("sp500")
            if prev and prev.get("headlines"):
                spx_headlines = prev["headlines"][:6]
                feed_note += "; reused prior headlines as backup"
                print("  [backup] reused previous SPX headlines")
        spx_doc = build_sp500(spy, spx_headlines, now, feed_note)
    else:
        prev = load_previous("sp500")
        week = monday_of_week(now).date().isoformat()
        if prev:
            spx_doc = prev
            spx_doc["updatedAt"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
            spx_doc["weekOf"] = week
            if spx_headlines:
                spx_doc["headlines"] = spx_headlines[:6]
            spx_doc["summary"] = clip(
                f"Automated digest week of {week}. SPY price APIs failed at run time; "
                "headlines/previous content retained. Use live SPY on the website.",
                1200,
            )
            print("  [backup] previous SPY digest + new headlines if any")
        else:
            spx_doc = {
                "version": 1,
                "topic": "sp500",
                "weekOf": week,
                "updatedAt": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "title": "Weekly S&P 500 digest",
                "summary": clip(
                    f"Automated digest week of {week}. Price feed unavailable; see RSS headlines and live site chart.",
                    1200,
                ),
                "technical": [
                    "S&P 500 large-cap U.S. equity index; retail access often via SPY ETF.",
                    "Use the website live SPY quote and chart when APIs fail in the updater.",
                ],
                "financial": [
                    "See headline list for earnings/rates/geopolitical context.",
                    "Educational only — not investment advice.",
                ],
                "headlines": spx_headlines[:6],
                "disclaimer": "Educational automated digest. Not financial advice.",
            }

    print("\n[6] Writing digests…")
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

    # Refresh sitemap.xml lastmod for the two digest hubs
    sitemap_path = ROOT / "sitemap.xml"
    if sitemap_path.is_file():
        today_iso = now.strftime("%Y-%m-%d")
        sm = sitemap_path.read_text(encoding="utf-8")
        for slug in ("crypto-latest.html", "sp500-latest.html"):
            sm = re.sub(
                rf"(<loc>https://talesofayounginvestor\.com/{re.escape(slug)}</loc>\s*<lastmod>)[^<]+(</lastmod>)",
                rf"\g<1>{today_iso}\g<2>",
                sm,
            )
        sitemap_path.write_text(sm, encoding="utf-8")
        print(f"  updated sitemap.xml lastmod → {today_iso}")

    # Prune old backups (keep latest 10 per topic)
    bdir = ROOT / "data" / "backups"
    if bdir.is_dir():
        for prefix in ("weekly-crypto-", "weekly-sp500-"):
            files = sorted(bdir.glob(f"{prefix}*.json"))
            for old in files[:-10]:
                try:
                    old.unlink()
                except OSError:
                    pass

    print("\nSUCCESS — multi-source update complete.")
    print("Refresh crypto-latest.html and sp500-latest.html (Ctrl+F5).")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Interrupted", file=sys.stderr)
        raise SystemExit(130)
