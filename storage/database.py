"""SQLite database with FTS5 full-text search."""

import sqlite3
import logging
from pathlib import Path

from config.settings import DB_PATH

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    url_hash TEXT UNIQUE NOT NULL,
    source TEXT NOT NULL,
    published TEXT NOT NULL,
    summary TEXT DEFAULT '',
    category TEXT DEFAULT '',
    collected_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS filings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL,
    ticker TEXT NOT NULL,
    filing_type TEXT NOT NULL,
    filed_date TEXT NOT NULL,
    url TEXT NOT NULL,
    description TEXT DEFAULT '',
    cik TEXT DEFAULT '',
    accession_number TEXT UNIQUE,
    collected_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS regulatory_updates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    agency TEXT NOT NULL,
    document_type TEXT NOT NULL,
    published_date TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE,
    abstract TEXT DEFAULT '',
    federal_register_number TEXT DEFAULT '',
    collected_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS market_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    date TEXT NOT NULL,
    open REAL NOT NULL,
    high REAL NOT NULL,
    low REAL NOT NULL,
    close REAL NOT NULL,
    volume INTEGER NOT NULL,
    change_pct REAL DEFAULT 0.0,
    collected_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(ticker, date)
);

CREATE TABLE IF NOT EXISTS papers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    authors TEXT DEFAULT '',
    journal TEXT DEFAULT '',
    published_date TEXT NOT NULL,
    pmid TEXT UNIQUE NOT NULL,
    abstract TEXT DEFAULT '',
    doi TEXT DEFAULT '',
    url TEXT DEFAULT '',
    collected_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS funding_deals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL,
    amount TEXT DEFAULT '',
    round_type TEXT DEFAULT '',
    headline TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE,
    source TEXT NOT NULL,
    published TEXT NOT NULL,
    investors TEXT DEFAULT '',
    collected_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS analysis_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_type TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    analysis TEXT NOT NULL,
    model_used TEXT NOT NULL,
    tokens_used INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(content_type, content_hash)
);

-- FTS5 virtual tables for full-text search
CREATE VIRTUAL TABLE IF NOT EXISTS articles_fts USING fts5(
    title, summary, source, category,
    content='articles',
    content_rowid='id'
);

CREATE VIRTUAL TABLE IF NOT EXISTS regulatory_fts USING fts5(
    title, abstract, agency,
    content='regulatory_updates',
    content_rowid='id'
);

CREATE VIRTUAL TABLE IF NOT EXISTS papers_fts USING fts5(
    title, abstract, authors, journal,
    content='papers',
    content_rowid='id'
);

-- Triggers to keep FTS in sync
CREATE TRIGGER IF NOT EXISTS articles_ai AFTER INSERT ON articles BEGIN
    INSERT INTO articles_fts(rowid, title, summary, source, category)
    VALUES (new.id, new.title, new.summary, new.source, new.category);
END;

CREATE TRIGGER IF NOT EXISTS articles_ad AFTER DELETE ON articles BEGIN
    INSERT INTO articles_fts(articles_fts, rowid, title, summary, source, category)
    VALUES ('delete', old.id, old.title, old.summary, old.source, old.category);
END;

CREATE TRIGGER IF NOT EXISTS regulatory_ai AFTER INSERT ON regulatory_updates BEGIN
    INSERT INTO regulatory_fts(rowid, title, abstract, agency)
    VALUES (new.id, new.title, new.abstract, new.agency);
END;

CREATE TRIGGER IF NOT EXISTS regulatory_ad AFTER DELETE ON regulatory_updates BEGIN
    INSERT INTO regulatory_fts(regulatory_fts, rowid, title, abstract, agency)
    VALUES ('delete', old.id, old.title, old.abstract, old.agency);
END;

CREATE TRIGGER IF NOT EXISTS papers_ai AFTER INSERT ON papers BEGIN
    INSERT INTO papers_fts(rowid, title, abstract, authors, journal)
    VALUES (new.id, new.title, new.abstract, new.authors, new.journal);
END;

CREATE TRIGGER IF NOT EXISTS papers_ad AFTER DELETE ON papers BEGIN
    INSERT INTO papers_fts(papers_fts, rowid, title, abstract, authors, journal)
    VALUES ('delete', old.id, old.title, old.abstract, old.authors, old.journal);
END;

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_articles_published ON articles(published);
CREATE INDEX IF NOT EXISTS idx_articles_category ON articles(category);
CREATE INDEX IF NOT EXISTS idx_filings_ticker ON filings(ticker);
CREATE INDEX IF NOT EXISTS idx_filings_filed_date ON filings(filed_date);
CREATE INDEX IF NOT EXISTS idx_market_data_ticker_date ON market_data(ticker, date);
CREATE INDEX IF NOT EXISTS idx_regulatory_published ON regulatory_updates(published_date);
CREATE INDEX IF NOT EXISTS idx_papers_published ON papers(published_date);
CREATE INDEX IF NOT EXISTS idx_funding_published ON funding_deals(published);
"""


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Get a database connection with WAL mode and FTS5 support."""
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(db_path: Path | None = None) -> None:
    """Create all tables, FTS indexes, and triggers."""
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
        logger.info("Database initialized at %s", db_path or DB_PATH)
    finally:
        conn.close()


def get_table_counts(db_path: Path | None = None) -> dict[str, int]:
    """Return row counts for all data tables."""
    tables = [
        "articles", "filings", "regulatory_updates",
        "market_data", "papers", "funding_deals", "analysis_cache",
    ]
    conn = get_connection(db_path)
    try:
        counts = {}
        for table in tables:
            row = conn.execute(f"SELECT COUNT(*) as cnt FROM {table}").fetchone()
            counts[table] = row["cnt"]
        return counts
    finally:
        conn.close()
