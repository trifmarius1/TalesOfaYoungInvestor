# Weekly market digest update (Tales of a Young Investor)

## Preferred: fully automatic (NO AI)

A Python script updates digests by itself using public market APIs + RSS feeds:

```bat
scripts\run-weekly-update.bat
```

or:

```bat
python scripts\update_weekly_digests.py
```

Install Windows weekly schedule (Mondays 09:00):

```bat
scripts\install-weekly-task.bat
```

That is the path that runs without Grok/AI help.

---

## Optional: AI-assisted rewrite (Grok scheduler)

The steps below are **optional** if you want richer narrative summaries written by an AI agent.
They are **not required** for automatic weekly updates.

Run this every week (or via a durable Grok scheduler) only if you want AI prose. Goal: refresh JSON digests that power the “Latest” pages.

## Files to update (only these)

- `data/weekly-crypto.json`
- `data/weekly-sp500.json`

Do **not** change unrelated site files unless a security fix is required for these digests.

## Research

1. Web-search recent (last 7 days) news and analysis for:
   - Bitcoin technical + financial
   - Ethereum technical + financial
   - S&P 500 / SPY technical + financial
2. Prefer reputable sources (Reuters, WSJ, Bloomberg, CNBC, S&P Global, CoinDesk, company IR, central banks, etc.).
3. Summarize neutrally. No “guaranteed returns”, no pump language.

## JSON schema (strict)

```json
{
  "version": 1,
  "topic": "crypto" | "sp500",
  "weekOf": "YYYY-MM-DD",
  "updatedAt": "ISO-8601 UTC",
  "title": "string max 120 chars",
  "summary": "string max 1200 chars",
  "technical": ["3–6 short strings, each max 400 chars"],
  "financial": ["3–6 short strings, each max 400 chars"],
  "headlines": [
    {
      "title": "max 200 chars",
      "source": "max 80 chars",
      "url": "https:// only",
      "date": "YYYY-MM-DD"
    }
  ],
  "disclaimer": "short educational disclaimer"
}
```

## Security rules

- Only `https://` URLs in headlines.
- No HTML/script in any string.
- No secrets, no API keys, no local file paths outside the project.
- Keep `version: 1`.
- Max 6 headlines each file.
- Escape JSON properly; valid UTF-8.

## After writing JSON, also regenerate embed JS (so digests work offline / file open)

Run in the project root:

```bash
python -c "import json; from pathlib import Path; root=Path('.');
for name,var in [('weekly-crypto','TOI_WEEKLY_CRYPTO'),('weekly-sp500','TOI_WEEKLY_SP500')]:
 d=json.loads((root/'data'/f'{name}.json').read_text(encoding='utf-8'));
 (root/'js'/f'{name}-data.js').write_text('window.%s = %s;\n'%(var,json.dumps(d,ensure_ascii=False,indent=2)),encoding='utf-8')"
```

Confirm both JSON files parse and both `js/weekly-*-data.js` files exist. Mention weekOf dates in the completion message.

## Local viewing (Windows)

Double-click `start-site.bat`, then open **http://127.0.0.1:8080/** in the browser (use **http**, not https).

If the console prints `Bad request version`, something probed HTTPS on the HTTP server — usually safe to ignore if the site still loads.
