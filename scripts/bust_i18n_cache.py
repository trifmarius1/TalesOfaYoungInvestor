from pathlib import Path
import re

files = [
    "index.html",
    "crypto-latest.html",
    "sp500-latest.html",
    "tales-whitepaper.html",
    "crypto-whitepapers.html",
    "wall-street-sp500-history.html",
    "sitemap.html",
    "404.html",
]
for f in files:
    p = Path(r"D:/YoungInvestor") / f
    t = p.read_text(encoding="utf-8")
    t2 = re.sub(
        r"(js/i18n(?:-ja|-ko|-es|-de|-fr|-ro|-page)?\.js)(?:\?v=[^\"']*)?",
        r"\1?v=7",
        t,
    )
    p.write_text(t2, encoding="utf-8")
    print(f, re.findall(r"js/i18n[^\"']+", t2))
