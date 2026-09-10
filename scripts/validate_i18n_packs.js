/**
 * Load i18n packs in a VM and compare required keys / language markers.
 * Exit 0 on success, 1 on failure. Prints JSON summary to stdout.
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.resolve(__dirname, "..", "js");
const packs = {
  es: { file: "i18n-es.js", global: "TOI_I18N_ES" },
  ja: { file: "i18n-ja.js", global: "TOI_I18N_JA" },
  ko: { file: "i18n-ko.js", global: "TOI_I18N_KO" },
  de: { file: "i18n-de.js", global: "TOI_I18N_DE" },
  fr: { file: "i18n-fr.js", global: "TOI_I18N_FR" },
  ro: { file: "i18n-ro.js", global: "TOI_I18N_RO" },
};

function loadPack(file, globalName) {
  const ctx = { window: {}, console };
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(path.join(root, file), "utf8"), ctx, {
    filename: file,
  });
  return ctx.window[globalName];
}

function leafKeys(obj, prefix) {
  const out = [];
  if (!obj || typeof obj !== "object") return out;
  for (const k of Object.keys(obj)) {
    const p = prefix ? prefix + "." + k : k;
    const v = obj[k];
    if (v && typeof v === "object") out.push(...leafKeys(v, p));
    else out.push(p);
  }
  return out;
}

function allStrings(obj, acc) {
  if (typeof obj === "string") acc.push(obj);
  else if (obj && typeof obj === "object") {
    for (const k of Object.keys(obj)) allStrings(obj[k], acc);
  }
  return acc;
}

function balancedHtml(s) {
  const tags = [];
  const re = /<\/?([a-zA-Z0-9]+)(\s[^>]*)?>/g;
  let m;
  while ((m = re.exec(s))) {
    const name = m[1].toLowerCase();
    if (m[0].startsWith("</")) {
      const last = tags.pop();
      if (last !== name) return false;
    } else if (!m[0].endsWith("/>")) {
      tags.push(name);
    }
  }
  return tags.length === 0;
}

const loaded = {};
const failures = [];
const checks = [];

function check(id, ok, detail) {
  checks.push({ id, ok, detail });
  if (!ok) failures.push({ id, detail });
}

for (const [lang, meta] of Object.entries(packs)) {
  try {
    loaded[lang] = loadPack(meta.file, meta.global);
    check("load-" + lang, !!loaded[lang], meta.global);
  } catch (e) {
    loaded[lang] = null;
    check("load-" + lang, false, String(e));
  }
}

const baseline = loaded.es ? leafKeys(loaded.es, "") : [];
check("baseline-es-keys", baseline.length > 40, "es keys=" + baseline.length);

for (const lang of ["de", "fr", "ro"]) {
  const dict = loaded[lang];
  if (!dict) continue;
  const keys = new Set(leafKeys(dict, ""));
  const missing = baseline.filter((k) => !keys.has(k));
  check("key-parity-" + lang, missing.length === 0, missing.length ? missing.join(",") : "superset of ES");
  check("docLang-" + lang, dict.docLang === lang, String(dict.docLang));
  check("brand-" + lang, typeof dict.brandTitle === "string" && dict.brandTitle.length > 8, dict.brandTitle);
  check("status-placeholder-" + lang, (dict.status.liveAll || "").includes("{t}"), dict.status.liveAll);
  check("html-audience-" + lang, balancedHtml(dict.audience.body), dict.audience.body.slice(0, 80));
  check("html-donations-lead-" + lang, balancedHtml(dict.donations.lead), "lead");
  check("html-donations-thanks-" + lang, balancedHtml(dict.donations.thanks), "thanks");
  check("html-donations-d1-" + lang, balancedHtml(dict.donations.d1), "d1");
}

check("de-brand", loaded.de && loaded.de.brandTitle.indexOf("Geschichten") !== -1, loaded.de && loaded.de.brandTitle);
check("fr-brand", loaded.fr && loaded.fr.brandTitle.indexOf("jeune") !== -1, loaded.fr && loaded.fr.brandTitle);
check("ro-brand", loaded.ro && loaded.ro.brandTitle.indexOf("tânăr") !== -1, loaded.ro && loaded.ro.brandTitle);

const deText = loaded.de ? allStrings(loaded.de, []).join("\n") : "";
const frText = loaded.fr ? allStrings(loaded.fr, []).join("\n") : "";
const roText = loaded.ro ? allStrings(loaded.ro, []).join("\n") : "";

check("de-umlaut", /[äöüÄÖÜß]/.test(deText), "German diacritics present");
check("fr-accent", /[éèêàçùôîïûœÉÈÀÇ]/.test(frText), "French diacritics present");
check("ro-comma-s", roText.includes("\u0219") || roText.includes("\u0218"), "U+0219 ș present");
check("ro-comma-t", roText.includes("\u021B") || roText.includes("\u021A"), "U+021B ț present");
check("ro-no-cedilla-s", !roText.includes("\u015F") && !roText.includes("\u015E"), "no cedilla ş");
check("ro-no-cedilla-t", !roText.includes("\u0163") && !roText.includes("\u0162"), "no cedilla ţ");

const forbiddenExact = {
  de: ["Beginning", "Live chat", "Copy address", "Financial Disclaimer", "Site map", "Open live chat"],
  fr: ["Beginning", "Live chat", "Copy address", "Financial Disclaimer", "Site map", "Open live chat"],
  ro: ["Beginning", "Live chat", "Copy address", "Financial Disclaimer", "Site map", "Open live chat"],
};
for (const lang of ["de", "fr", "ro"]) {
  const dict = loaded[lang];
  if (!dict) continue;
  const navVals = Object.values(dict.nav || {});
  const uiVals = [
    dict.nav.beginning,
    dict.nav.donate,
    dict.disclaimer.title,
    dict.donations.copy,
    dict.chat.fab,
    dict.chat.open,
    dict.footer.sitemap,
  ];
  const hit = forbiddenExact[lang].filter((w) => uiVals.includes(w) || navVals.includes(w));
  check("no-english-ui-" + lang, hit.length === 0, hit.length ? hit.join(",") : "UI chrome translated");
}

const brands = ["de", "fr", "ro", "es", "ja", "ko"]
  .map((l) => loaded[l] && loaded[l].brandTitle)
  .filter(Boolean);
check("unique-brands", new Set(brands).size === brands.length, brands.join(" | "));

check("de-not-fr", loaded.de && loaded.fr && loaded.de.brandTitle !== loaded.fr.brandTitle, "de != fr");
check("fr-not-ro", loaded.fr && loaded.ro && loaded.fr.brandTitle !== loaded.ro.brandTitle, "fr != ro");
check("cross-de-no-fr-global", !fs.readFileSync(path.join(root, "i18n-de.js"), "utf8").includes("TOI_I18N_FR"), "de pack");
check("cross-fr-no-de-global", !fs.readFileSync(path.join(root, "i18n-fr.js"), "utf8").includes("TOI_I18N_DE"), "fr pack");
check("cross-ro-no-de-global", !fs.readFileSync(path.join(root, "i18n-ro.js"), "utf8").includes("TOI_I18N_DE"), "ro pack");

const empty = [];
for (const lang of ["de", "fr", "ro"]) {
  const dict = loaded[lang];
  if (!dict) continue;
  for (const k of leafKeys(dict, "")) {
    const parts = k.split(".");
    let cur = dict;
    for (const p of parts) cur = cur[p];
    if (typeof cur === "string" && cur.trim() === "") empty.push(lang + ":" + k);
  }
}
check("no-empty-strings", empty.length === 0, empty.length ? empty.join(",") : "all filled");

const out = {
  ok: failures.length === 0,
  failCount: failures.length,
  passCount: checks.filter((c) => c.ok).length,
  total: checks.length,
  failures,
  checks,
};
process.stdout.write(JSON.stringify(out, null, 2));
process.exit(failures.length ? 1 : 0);
