"""Reusable query functions for the intelligence database."""

import sqlite3
from datetime import datetime, timedelta

from storage.database import get_connection


def _rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict]:
    """Convert sqlite3.Row objects to plain dicts."""
    return [dict(row) for row in rows]


def get_todays_articles(source: str | None = None) -> list[dict]:
    """Get articles published today, optionally filtered by source."""
    conn = get_connection()
    try:
        today = datetime.utcnow().strftime("%Y-%m-%d")
        if source:
            rows = conn.execute(
                "SELECT * FROM articles WHERE published >= ? AND source = ? ORDER BY published DESC",
                (today, source),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM articles WHERE published >= ? ORDER BY published DESC",
                (today,),
            ).fetchall()
        return _rows_to_dicts(rows)
    finally:
        conn.close()


def get_recent_articles(days: int = 1) -> list[dict]:
    """Get articles from the last N days."""
    conn = get_connection()
    try:
        since = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")
        rows = conn.execute(
            "SELECT * FROM articles WHERE published >= ? ORDER BY published DESC",
            (since,),
        ).fetchall()
        return _rows_to_dicts(rows)
    finally:
        conn.close()


def get_recent_filings(days: int = 7) -> list[dict]:
    """Get SEC filings from the last N days."""
    conn = get_connection()
    try:
        since = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")
        rows = conn.execute(
            "SELECT * FROM filings WHERE filed_date >= ? ORDER BY filed_date DESC",
            (since,),
        ).fetchall()
        return _rows_to_dicts(rows)
    finally:
        conn.close()


def get_recent_regulatory(days: int = 7) -> list[dict]:
    """Get regulatory updates from the last N days."""
    conn = get_connection()
    try:
        since = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")
        rows = conn.execute(
            "SELECT * FROM regulatory_updates WHERE published_date >= ? ORDER BY published_date DESC",
            (since,),
        ).fetchall()
        return _rows_to_dicts(rows)
    finally:
        conn.close()


def get_market_snapshot(date: str | None = None) -> list[dict]:
    """Get the latest market data for all tickers on a given date."""
    conn = get_connection()
    try:
        if date is None:
            # Get the most recent date with data
            row = conn.execute("SELECT MAX(date) as max_date FROM market_data").fetchone()
            date = row["max_date"] if row and row["max_date"] else datetime.utcnow().strftime("%Y-%m-%d")
        rows = conn.execute(
            "SELECT * FROM market_data WHERE date = ? ORDER BY change_pct DESC",
            (date,),
        ).fetchall()
        return _rows_to_dicts(rows)
    finally:
        conn.close()


def get_recent_papers(days: int = 7) -> list[dict]:
    """Get research papers from the last N days."""
    conn = get_connection()
    try:
        since = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")
        rows = conn.execute(
            "SELECT * FROM papers WHERE published_date >= ? ORDER BY published_date DESC",
            (since,),
        ).fetchall()
        return _rows_to_dicts(rows)
    finally:
        conn.close()


def get_recent_funding(days: int = 7) -> list[dict]:
    """Get funding deals from the last N days."""
    conn = get_connection()
    try:
        since = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")
        rows = conn.execute(
            "SELECT * FROM funding_deals WHERE published >= ? ORDER BY published DESC",
            (since,),
        ).fetchall()
        return _rows_to_dicts(rows)
    finally:
        conn.close()


def search_all(query: str, limit: int = 50) -> dict[str, list[dict]]:
    """Full-text search across articles, regulatory updates, and papers."""
    conn = get_connection()
    results: dict[str, list[dict]] = {}
    try:
        # Search articles
        rows = conn.execute(
            """SELECT a.* FROM articles a
               JOIN articles_fts fts ON a.id = fts.rowid
               WHERE articles_fts MATCH ?
               ORDER BY rank LIMIT ?""",
            (query, limit),
        ).fetchall()
        results["articles"] = _rows_to_dicts(rows)

        # Search regulatory
        rows = conn.execute(
            """SELECT r.* FROM regulatory_updates r
               JOIN regulatory_fts fts ON r.id = fts.rowid
               WHERE regulatory_fts MATCH ?
               ORDER BY rank LIMIT ?""",
            (query, limit),
        ).fetchall()
        results["regulatory"] = _rows_to_dicts(rows)

        # Search papers
        rows = conn.execute(
            """SELECT p.* FROM papers p
               JOIN papers_fts fts ON p.id = fts.rowid
               WHERE papers_fts MATCH ?
               ORDER BY rank LIMIT ?""",
            (query, limit),
        ).fetchall()
        results["papers"] = _rows_to_dicts(rows)

        return results
    finally:
        conn.close()


def get_collection_stats() -> dict[str, dict]:
    """Get collection statistics per table — total count and latest entry date."""
    conn = get_connection()
    try:
        stats = {}
        table_date_cols = {
            "articles": "published",
            "filings": "filed_date",
            "regulatory_updates": "published_date",
            "market_data": "date",
            "papers": "published_date",
            "funding_deals": "published",
        }
        for table, date_col in table_date_cols.items():
            row = conn.execute(
                f"SELECT COUNT(*) as total, MAX({date_col}) as latest FROM {table}"
            ).fetchone()
            stats[table] = {"total": row["total"], "latest": row["latest"]}
        return stats
    finally:
        conn.close()
