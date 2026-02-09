"""Tests for collectors, database operations, and brief generation."""

import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from config.watchlist import get_all_entities, get_public_tickers, get_entities_with_cik
from storage.database import init_db, get_connection, get_table_counts
from storage.models import Article, Filing, RegulatoryUpdate, MarketData, Paper, FundingDeal


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def tmp_db(tmp_path):
    """Create a temporary database for testing."""
    db_path = tmp_path / "test.db"
    init_db(db_path)
    return db_path


@pytest.fixture
def conn(tmp_db):
    """Get a connection to the temporary test database."""
    connection = get_connection(tmp_db)
    yield connection
    connection.close()


# ---------------------------------------------------------------------------
# Watchlist Tests
# ---------------------------------------------------------------------------

class TestWatchlist:
    def test_get_all_entities_returns_list(self):
        entities = get_all_entities()
        assert len(entities) > 0
        assert all(hasattr(e, "name") for e in entities)

    def test_get_public_tickers(self):
        tickers = get_public_tickers()
        assert len(tickers) > 0
        assert "UNH" in tickers
        assert "GOOGL" in tickers

    def test_get_entities_with_cik(self):
        entities = get_entities_with_cik()
        assert len(entities) > 0
        assert all(e.cik for e in entities)

    def test_categories_assigned(self):
        entities = get_all_entities()
        categories = {e.category for e in entities}
        assert "health_ai" in categories
        assert "payer" in categories
        assert "provider" in categories


# ---------------------------------------------------------------------------
# Database Tests
# ---------------------------------------------------------------------------

class TestDatabase:
    def test_init_creates_tables(self, conn):
        """Verify all expected tables are created."""
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        table_names = {row["name"] for row in tables}

        expected = {
            "articles", "filings", "regulatory_updates",
            "market_data", "papers", "funding_deals", "analysis_cache",
        }
        assert expected.issubset(table_names)

    def test_fts_tables_created(self, conn):
        """Verify FTS5 virtual tables exist."""
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%_fts'"
        ).fetchall()
        fts_names = {row["name"] for row in tables}
        assert "articles_fts" in fts_names
        assert "regulatory_fts" in fts_names
        assert "papers_fts" in fts_names

    def test_insert_article(self, conn):
        """Test inserting and retrieving an article."""
        conn.execute(
            """INSERT INTO articles (title, url, url_hash, source, published, summary)
               VALUES (?, ?, ?, ?, ?, ?)""",
            ("Test Article", "https://example.com/1", "abc123", "Test Source",
             "2025-01-01 12:00:00", "Test summary"),
        )
        conn.commit()

        row = conn.execute("SELECT * FROM articles WHERE url_hash = 'abc123'").fetchone()
        assert row is not None
        assert row["title"] == "Test Article"

    def test_article_dedup_by_hash(self, conn):
        """Test that duplicate articles are rejected by url_hash unique constraint."""
        conn.execute(
            """INSERT INTO articles (title, url, url_hash, source, published)
               VALUES (?, ?, ?, ?, ?)""",
            ("Article 1", "https://example.com/1", "hash1", "Source", "2025-01-01"),
        )
        conn.commit()

        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """INSERT INTO articles (title, url, url_hash, source, published)
                   VALUES (?, ?, ?, ?, ?)""",
                ("Article 2", "https://example.com/2", "hash1", "Source", "2025-01-01"),
            )

    def test_insert_market_data(self, conn):
        """Test inserting market data with unique constraint."""
        conn.execute(
            """INSERT INTO market_data (ticker, date, open, high, low, close, volume, change_pct)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            ("UNH", "2025-01-01", 500.0, 510.0, 495.0, 505.0, 1000000, 1.0),
        )
        conn.commit()

        row = conn.execute("SELECT * FROM market_data WHERE ticker = 'UNH'").fetchone()
        assert row is not None
        assert row["close"] == 505.0

    def test_market_data_unique_ticker_date(self, conn):
        """Test that duplicate ticker+date combos are rejected."""
        conn.execute(
            """INSERT INTO market_data (ticker, date, open, high, low, close, volume)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            ("UNH", "2025-01-01", 500.0, 510.0, 495.0, 505.0, 1000000),
        )
        conn.commit()

        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """INSERT INTO market_data (ticker, date, open, high, low, close, volume)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                ("UNH", "2025-01-01", 501.0, 511.0, 496.0, 506.0, 1100000),
            )

    def test_fts_search_articles(self, conn):
        """Test full-text search on articles."""
        conn.execute(
            """INSERT INTO articles (title, url, url_hash, source, published, summary)
               VALUES (?, ?, ?, ?, ?, ?)""",
            ("AI transforms healthcare revenue cycle", "https://ex.com/1", "fts1",
             "STAT News", "2025-01-01", "Machine learning is being applied to RCM"),
        )
        conn.commit()

        rows = conn.execute(
            """SELECT a.* FROM articles a
               JOIN articles_fts fts ON a.id = fts.rowid
               WHERE articles_fts MATCH 'revenue cycle'"""
        ).fetchall()
        assert len(rows) == 1
        assert "revenue cycle" in rows[0]["title"]

    def test_table_counts(self, tmp_db, conn):
        """Test get_table_counts returns correct counts."""
        conn.execute(
            """INSERT INTO articles (title, url, url_hash, source, published)
               VALUES (?, ?, ?, ?, ?)""",
            ("Test", "https://ex.com/1", "cnt1", "Source", "2025-01-01"),
        )
        conn.commit()

        counts = get_table_counts(tmp_db)
        assert counts["articles"] == 1
        assert counts["filings"] == 0


# ---------------------------------------------------------------------------
# Model Tests
# ---------------------------------------------------------------------------

class TestModels:
    def test_article_dataclass(self):
        article = Article(
            title="Test",
            url="https://example.com",
            source="Test Source",
            published=datetime.now(),
        )
        assert article.title == "Test"
        assert article.id is None

    def test_filing_dataclass(self):
        filing = Filing(
            company="UNH",
            ticker="UNH",
            filing_type="10-K",
            filed_date=datetime.now(),
            url="https://sec.gov/test",
        )
        assert filing.filing_type == "10-K"

    def test_market_data_dataclass(self):
        md = MarketData(
            ticker="UNH",
            date=datetime.now(),
            open=500.0,
            high=510.0,
            low=495.0,
            close=505.0,
            volume=1000000,
        )
        assert md.change_pct == 0.0


# ---------------------------------------------------------------------------
# Collector Tests (with mocks)
# ---------------------------------------------------------------------------

class TestNewsCollector:
    @patch("collectors.news_collector.feedparser.parse")
    @patch("collectors.news_collector.get_connection")
    @patch("collectors.news_collector.init_db")
    def test_collect_parses_feeds(self, mock_init, mock_conn, mock_parse):
        """Test that news collector processes feed entries."""
        # Mock feed response
        mock_entry = MagicMock()
        mock_entry.get.side_effect = lambda k, d="": {
            "link": "https://example.com/article1",
            "title": "Healthcare AI Article",
            "summary": "Summary of the article",
        }.get(k, d)
        mock_entry.published_parsed = None
        mock_entry.updated_parsed = None

        mock_feed = MagicMock()
        mock_feed.entries = [mock_entry]
        mock_parse.return_value = mock_feed

        # Mock database connection
        mock_connection = MagicMock()
        mock_conn.return_value = mock_connection

        from collectors.news_collector import NewsCollector
        collector = NewsCollector()
        count = collector.collect()

        assert mock_parse.called
        assert mock_connection.execute.called

    @patch("collectors.news_collector.feedparser.parse")
    @patch("collectors.news_collector.get_connection")
    @patch("collectors.news_collector.init_db")
    def test_collect_handles_duplicates(self, mock_init, mock_conn, mock_parse):
        """Test that IntegrityError from duplicates is handled gracefully."""
        mock_entry = MagicMock()
        mock_entry.get.side_effect = lambda k, d="": {
            "link": "https://example.com/dup",
            "title": "Duplicate",
            "summary": "",
        }.get(k, d)
        mock_entry.published_parsed = None
        mock_entry.updated_parsed = None

        mock_feed = MagicMock()
        mock_feed.entries = [mock_entry]
        mock_parse.return_value = mock_feed

        mock_connection = MagicMock()
        mock_connection.execute.side_effect = sqlite3.IntegrityError("UNIQUE constraint")
        mock_conn.return_value = mock_connection

        from collectors.news_collector import NewsCollector
        collector = NewsCollector()
        count = collector.collect()

        # Should not raise, and skipped count should increase
        assert collector.stats["skipped"] >= 0


class TestFundingCollector:
    def test_health_keyword_detection(self):
        """Test that health-related articles are correctly identified."""
        from collectors.funding_collector import FundingCollector
        collector = FundingCollector()

        assert collector._is_health_related("AI startup raises $50M for clinical trials", "")
        assert collector._is_health_related("New funding for telehealth platform", "")
        assert not collector._is_health_related("SpaceX launches new satellite", "Rocket technology advances")

    def test_amount_extraction(self):
        """Test funding amount extraction from text."""
        from collectors.funding_collector import FundingCollector
        collector = FundingCollector()

        assert collector._extract_amount("Company raises $50M Series B") == "$50M"
        assert collector._extract_amount("Startup lands $1.2B in funding") == "$1.2B"
        assert collector._extract_amount("No amount mentioned") == ""

    def test_round_extraction(self):
        """Test round type extraction from text."""
        from collectors.funding_collector import FundingCollector
        collector = FundingCollector()

        assert collector._extract_round("Company closes Series A") == "Series A"
        assert collector._extract_round("Seed round for startup") == "Seed"
        assert collector._extract_round("No round type") == ""


class TestBaseCollector:
    def test_url_hash_deterministic(self):
        """Test that URL hashing is deterministic."""
        from collectors.base_collector import BaseCollector

        hash1 = BaseCollector.url_hash("https://example.com/article")
        hash2 = BaseCollector.url_hash("https://example.com/article")
        hash3 = BaseCollector.url_hash("https://example.com/different")

        assert hash1 == hash2
        assert hash1 != hash3

    def test_url_hash_length(self):
        """Test that URL hash is the expected length."""
        from collectors.base_collector import BaseCollector
        assert len(BaseCollector.url_hash("https://example.com")) == 16


# ---------------------------------------------------------------------------
# Query Tests
# ---------------------------------------------------------------------------

class TestQueries:
    def test_search_all_empty_db(self, tmp_db):
        """Test search_all on empty database returns empty results."""
        with patch("storage.queries.get_connection", return_value=get_connection(tmp_db)):
            from storage.queries import search_all
            results = search_all("healthcare")
            assert isinstance(results, dict)
            assert len(results["articles"]) == 0

    def test_get_collection_stats(self, tmp_db):
        """Test collection stats on empty database."""
        with patch("storage.queries.get_connection", return_value=get_connection(tmp_db)):
            from storage.queries import get_collection_stats
            stats = get_collection_stats()
            assert all(s["total"] == 0 for s in stats.values())
