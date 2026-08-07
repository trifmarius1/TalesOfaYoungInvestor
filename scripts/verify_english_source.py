from pathlib import Path
import re

t = Path(r"D:/YoungInvestor/index.html").read_text(encoding="utf-8")
checks = [
    ("Chapter 1 title EN", "The Beginning (2017)" in t),
    ("Chapter 1 body EN", "It was late 2017" in t),
    ("Chapter 4 HODL EN", "buy and HODL" in t or "HODL" in t),
    ("Financial Disclaimer EN", "Financial Disclaimer" in t),
    ("no full Japanese chapter title as source", "始まり（2017年）" not in t),
    ("brand title EN in HTML", "Tales of a Young Investor" in t),
]
for name, ok in checks:
    print(("OK" if ok else "FAIL"), name)
