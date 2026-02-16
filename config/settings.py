"""Application settings — loads from .env and provides defaults."""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = Path(os.getenv("DATABASE_PATH", str(DATA_DIR / "healthcare_intel.db")))
REPORTS_DIR = DATA_DIR / "reports"
TEMPLATES_DIR = BASE_DIR / "reports" / "templates"

# Ensure data directories exist
DATA_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Anthropic
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL_DAILY = os.getenv("CLAUDE_MODEL_DAILY", "claude-sonnet-4-5-20250929")
CLAUDE_MODEL_WEEKLY = os.getenv("CLAUDE_MODEL_WEEKLY", "claude-opus-4-6")
CLAUDE_MAX_TOKENS = int(os.getenv("CLAUDE_MAX_TOKENS", "4096"))

# SEC EDGAR — requires "Name email@domain.com" format for fair access policy
SEC_USER_AGENT = os.getenv("SEC_USER_AGENT", "")

# NCBI/PubMed — requires real email for Entrez API (they'll contact you if usage is excessive)
NCBI_EMAIL = os.getenv("NCBI_EMAIL", "")

# Rate limiting (seconds between requests)
RATE_LIMIT_SEC = float(os.getenv("RATE_LIMIT_SEC", "1.0"))
RATE_LIMIT_RSS = float(os.getenv("RATE_LIMIT_RSS", "0.5"))

# Collection defaults
MAX_ARTICLES_PER_FEED = int(os.getenv("MAX_ARTICLES_PER_FEED", "20"))
MAX_FILINGS_PER_TICKER = int(os.getenv("MAX_FILINGS_PER_TICKER", "5"))
PUBMED_MAX_RESULTS = int(os.getenv("PUBMED_MAX_RESULTS", "25"))
