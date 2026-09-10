import pathlib, re
root = pathlib.Path(r"D:/YoungInvestor/js")
expected = {
    "i18n-ja.js": "TOI_I18N_JA",
    "i18n-ko.js": "TOI_I18N_KO",
    "i18n-es.js": "TOI_I18N_ES",
    "i18n-de.js": "TOI_I18N_DE",
    "i18n-fr.js": "TOI_I18N_FR",
    "i18n-ro.js": "TOI_I18N_RO",
    "i18n.js": None,
}
for name, global_name in expected.items():
    t = (root / name).read_text(encoding="utf-8")
    m = re.search(r"window\.(TOI_I18N_\w+)", t)
    b = re.search(r'brandTitle:\s*"([^"]+)"', t)
    print(name, m.group(1) if m else "-", b.group(1) if b else "-")
    if global_name and (not m or m.group(1) != global_name):
        print("  BUG: expected", global_name)
    # ensure packs don't redefine wrong global
    if name != "i18n-ja.js" and name != "i18n.js" and "TOI_I18N_JA" in t:
        print("  BUG: file references JA")
