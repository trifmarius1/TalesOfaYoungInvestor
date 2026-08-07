import pathlib, re
root = pathlib.Path(r"D:/YoungInvestor/js")
for name in ["i18n-ja.js", "i18n-ko.js", "i18n-es.js", "i18n.js"]:
    t = (root / name).read_text(encoding="utf-8")
    m = re.search(r"window\.(TOI_I18N_\w+)", t)
    b = re.search(r'brandTitle:\s*"([^"]+)"', t)
    print(name, m.group(1) if m else "-", b.group(1) if b else "-")
    # ensure packs don't redefine wrong global
    if name == "i18n-ko.js" and "TOI_I18N_JA" in t:
        print("  BUG: KO file references JA")
    if name == "i18n-es.js" and "TOI_I18N_JA" in t:
        print("  BUG: ES file references JA")
