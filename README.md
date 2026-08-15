# Trademark Clearance Scout

A command-line research aid for **pre-filing trademark clearance**: give it
a proposed mark name and one or more [Nice classification](https://www.wipo.int/classifications/nice/en/)
numbers, and it searches whichever official trademark databases it can
reach programmatically, fuzzy-matches candidates against your mark, and
writes a single Markdown report grouping results into High/Medium/Low risk
tiers with a plain-English reason for every tier assignment.

> **This is a screening aid, not a legal opinion.** It speeds up manual
> review — it does not replace a professional trademark clearance search or
> attorney review before filing or launching a mark. See [Limitations](#limitations).

## What it does

1. Takes a mark name (e.g. `Toggler`) and class number(s) (e.g. `9,42`).
2. Searches each configured official data source for exact and
   similar/phonetic matches, using [Levenshtein distance](https://en.wikipedia.org/wiki/Levenshtein_distance)
   and [Metaphone/Soundex](https://en.wikipedia.org/wiki/Metaphone) (via the
   [`jellyfish`](https://pypi.org/project/jellyfish/) library — no
   hand-rolled fuzzy matching).
3. Classifies every result into a risk tier based on text similarity, Nice
   class overlap, and registration status, with a transparent rationale
   (e.g. *"Exact text match (100% text similarity) · Status: LIVE
   (Registered) · Class 9 — overlaps requested class(es) 9 → High risk"*).
4. Writes one Markdown report: summary counts, full detail grouped by tier
   (highest first), and a clearly separated section for sources that
   require a **manual** search, with a direct link and the exact search
   steps to run.

## Data sources

| Source | How it's accessed | Notes |
|---|---|---|
| USPTO | Official search API, API-key gated | Requires `USPTO_API_KEY`. Falls back to a manual search link if the key is missing or the API call fails for any reason (see [Verifying API endpoints](#verifying-api-endpoints)). |
| EUIPO | Official eSearch Plus API, OAuth2 client-credentials | Requires `EUIPO_CLIENT_ID` / `EUIPO_CLIENT_SECRET`. Same graceful fallback to a manual link on any failure. |
| WIPO Global Brand Database | **Manual only, always** | Its API is restricted to IP offices with a signed collaboration agreement and isn't available to third-party tools; its public web UI is CAPTCHA-protected. This tool never automates it — it always outputs a direct search link + the fields to fill in. |
| UK IPO | **Manual only, always** | No general-purpose public search API exists today (a bulk-data API has only been announced for a future date). This tool never scrapes the web form — it outputs the search URL and exact steps to run the same search by hand. |

No source is ever scraped or automated against bot-detection/CAPTCHA. If a
source doesn't have a documented public API, or a live API call fails for
any reason, the tool reports it as "manual step required" in the output
rather than failing silently, crashing, or falling back to scraping.

## Limitations

- **Not exhaustive.** Only the sources above are covered. It does not check
  state-level (US) or common-law/unregistered use, domain names, design/
  logo marks, or every national trademark office.
- **Nice-class overlap is a simple binary check** — "does the result share
  at least one class number with what you asked for" — not a model of
  USPTO/EUIPO "coordinated class" relationships. A mark in a *related but
  different* class may be riskier than this tool's tiering reflects; use
  judgment, especially near class boundaries.
- **USPTO/EUIPO endpoint details may drift.** This tool was built against
  the best publicly documented API shape at the time; if either provider
  has changed their endpoint, every call fails closed to a manual-search
  entry (see below) rather than crashing or giving wrong results.
- **Fuzzy matching is approximate.** It will miss some real conflicts
  (e.g. translations, transliterations, distinctive logos with no similar
  wordmark) and may flag coincidental phonetic collisions as low risk.
- This tool does not store or transmit your search terms anywhere beyond
  the configured APIs and your local machine.

## Setup

Requires Python 3.10+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate       macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Then edit `.env` and fill in whichever API credentials you have:

- **USPTO**: register a free account and API key at <https://my.uspto.gov/>.
- **EUIPO**: register a free Client ID/Secret at <https://dev.euipo.europa.eu/>.

You do **not** need either key to run the tool — sources without
credentials are simply reported as "manual step required" instead of
being skipped silently.

### Verifying API endpoints

USPTO and EUIPO have both changed their trademark-search infrastructure
before, and this tool's default endpoint URLs (`config.py` /
`.env.example`) reflect the best publicly documented shape available when
it was written. If a source unexpectedly falls back to "manual step
required" even with valid credentials, check the provider's current
developer docs (<https://data.uspto.gov/apis>, <https://dev.euipo.europa.eu/>)
and override the endpoint via `USPTO_SEARCH_BASE_URL` / `EUIPO_BASE_URL` /
`EUIPO_AUTH_URL` in your `.env`.

## Usage

```bash
# Real search (uses whatever API credentials are configured in .env)
python -m tmscout --mark "Toggler" --classes 9,42

# Try it without any API keys or network access, using bundled synthetic
# demo data (clearly fake — Acme/ExampleCo placeholders):
python -m tmscout --demo

# Custom output path
python -m tmscout --mark "Toggler" --classes 9 --output output/toggler.md
```

Each run writes a timestamped Markdown report to `output/` (gitignored —
see [Security notes](#security-notes)) and prints a one-line summary.

## Security notes

- `output/`, `cache/`, and `logs/` are gitignored. Search history can
  reveal an unreleased brand name before launch, so nothing that records
  what was searched is meant to leave your machine.
- `.env` is gitignored; only `.env.example` (placeholders) is committed.
- API keys are read from environment variables / `.env` only — never
  hardcoded.
- A lightweight on-disk cache (`cache/`) avoids re-hitting rate-limited
  APIs for repeated queries during a session; disable with
  `TMSCOUT_CACHE_ENABLED=false`.

## Development

```bash
pytest
pip-audit
```

## License

[MIT](LICENSE)
