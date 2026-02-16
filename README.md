# Healthcare Intelligence System

A personal intelligence tool that collects, analyzes, and synthesizes healthcare industry data into actionable daily and weekly briefs. Tracks market movements, regulatory shifts, funding rounds, SEC filings, research papers, and industry news — all focused on healthcare. Built for operators, investors, PMs, consultants, and analysts who need to stay current without drowning in noise.

## Quick Start

```bash
git clone https://github.com/seshn/healthcare_analyst.git
cd healthcare_analyst

python3 -m venv venv
source venv/bin/activate

pip install -e ".[dev]"

cp .env.example .env
# Edit .env with your API keys (Anthropic, SEC, NCBI)

# Collect data
python -m cli.main collect --all

# Generate a brief
python -m cli.main brief --daily
```

## CLI Commands

```bash
# Collect from all sources
python -m cli.main collect --all

# Collect from specific sources
python -m cli.main collect --news --sec --market

# Generate briefs
python -m cli.main brief --daily              # Internal daily brief
python -m cli.main brief --weekly             # Strategic weekly report
python -m cli.main brief --publish            # Copyright-safe publishable brief
python -m cli.main brief --daily --days 3     # Include last 3 days of data

# Search across all collected data
python -m cli.main search "ambient AI"

# Check database status
python -m cli.main status

# Verbose logging
python -m cli.main -v collect --all
```

## What It Tracks

| Source | What | How |
|--------|------|-----|
| **News** | Healthcare industry news from 8 RSS feeds | STAT News, Fierce Healthcare, Becker's, etc. |
| **SEC Filings** | 10-K, 10-Q, 8-K filings for tracked companies | EDGAR API |
| **Market Data** | Stock prices and movements for ~20 public healthcare companies | Yahoo Finance |
| **Regulatory** | Federal Register rules from HHS, CMS, FDA, ONC | Federal Register API |
| **Research** | Clinical AI and health IT papers | PubMed/NCBI Entrez |
| **Funding** | Healthcare and biotech funding rounds | TechCrunch Health, Rock Health, Fierce Biotech |

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                    CLI (Click)                       │
│         collect | brief | search | status           │
└──────────────┬──────────────────────┬───────────────┘
               │                      │
    ┌──────────▼──────────┐  ┌───────▼────────┐
    │     Collectors      │  │    Reports      │
    │  news  sec  market  │  │  daily_brief    │
    │  regulatory         │  │  weekly_report  │
    │  research  funding  │  │  publishable    │
    └──────────┬──────────┘  └───────┬────────┘
               │                      │
    ┌──────────▼──────────────────────▼───────┐
    │              Storage (SQLite)            │
    │         database | models | queries      │
    └──────────────────┬──────────────────────┘
                       │
              ┌────────▼────────┐
              │  Analysis       │
              │  claude_client  │
              │  summarizer     │
              └─────────────────┘
```

## Configuration

Copy `.env.example` to `.env` and fill in:

- **`ANTHROPIC_API_KEY`** — required for brief generation (Claude)
- **`SEC_USER_AGENT`** — required for SEC filings (`"Your Name your@email.com"` format, per EDGAR fair access policy)
- **`NCBI_EMAIL`** — required for PubMed queries (NCBI Entrez policy)

The tracking universe (companies, tickers, CIKs) is defined in `config/watchlist.py`. News feeds and search terms are in `config/sources.py`.

## Tests

```bash
python -m pytest tests/ -v
```

## License

MIT
