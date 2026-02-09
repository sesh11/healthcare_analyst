"""Data models for all collected entity types."""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Article:
    """News article from RSS feeds."""
    title: str
    url: str
    source: str
    published: datetime
    summary: str = ""
    category: str = ""
    url_hash: str = ""
    id: int | None = None
    collected_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Filing:
    """SEC EDGAR filing."""
    company: str
    ticker: str
    filing_type: str  # 10-K, 10-Q, 8-K
    filed_date: datetime
    url: str
    description: str = ""
    cik: str = ""
    accession_number: str = ""
    id: int | None = None
    collected_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class RegulatoryUpdate:
    """Federal Register or agency regulatory update."""
    title: str
    agency: str
    document_type: str  # rule, proposed_rule, notice
    published_date: datetime
    url: str
    abstract: str = ""
    federal_register_number: str = ""
    id: int | None = None
    collected_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class MarketData:
    """Daily stock market data for a tracked ticker."""
    ticker: str
    date: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    change_pct: float = 0.0
    id: int | None = None
    collected_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Paper:
    """PubMed research paper."""
    title: str
    authors: str
    journal: str
    published_date: datetime
    pmid: str
    abstract: str = ""
    doi: str = ""
    url: str = ""
    id: int | None = None
    collected_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class FundingDeal:
    """VC / startup funding round from RSS feeds."""
    company: str
    amount: str  # Keep as string since formats vary ("$50M", "undisclosed")
    round_type: str  # Series A, B, etc.
    headline: str
    url: str
    source: str
    published: datetime
    investors: str = ""
    id: int | None = None
    collected_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class AnalysisCache:
    """Cached Claude analysis result."""
    content_type: str  # daily_brief, weekly_report, publishable
    content_hash: str
    analysis: str
    model_used: str
    tokens_used: int = 0
    id: int | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)
