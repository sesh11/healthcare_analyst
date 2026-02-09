"""Collect healthcare news articles from RSS feeds."""

import logging
import sqlite3
from datetime import datetime
from time import mktime

import feedparser

from collectors.base_collector import BaseCollector
from config.settings import MAX_ARTICLES_PER_FEED, RATE_LIMIT_RSS
from config.sources import NEWS_RSS_FEEDS
from storage.database import get_connection, init_db

logger = logging.getLogger(__name__)


class NewsCollector(BaseCollector):
    """Collects articles from healthcare RSS feeds."""

    name = "news"

    def __init__(self):
        super().__init__(rate_limit=RATE_LIMIT_RSS)

    def _parse_entry_date(self, entry: feedparser.FeedParserDict) -> str:
        """Extract published date from feed entry."""
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            return datetime.fromtimestamp(mktime(entry.published_parsed)).strftime("%Y-%m-%d %H:%M:%S")
        if hasattr(entry, "updated_parsed") and entry.updated_parsed:
            return datetime.fromtimestamp(mktime(entry.updated_parsed)).strftime("%Y-%m-%d %H:%M:%S")
        return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

    def collect(self) -> int:
        """Fetch all RSS feeds and store new articles. Returns count of new records."""
        init_db()
        conn = get_connection()
        new_count = 0

        try:
            for source_name, feed_url in NEWS_RSS_FEEDS.items():
                self._rate_limit_wait()
                try:
                    feed = feedparser.parse(feed_url)
                    entries = feed.entries[:MAX_ARTICLES_PER_FEED]
                    logger.info("Fetched %d entries from %s", len(entries), source_name)

                    for entry in entries:
                        url = entry.get("link", "")
                        if not url:
                            continue

                        uhash = self.url_hash(url)
                        title = entry.get("title", "").strip()
                        summary = entry.get("summary", "").strip()[:2000]
                        published = self._parse_entry_date(entry)

                        try:
                            conn.execute(
                                """INSERT INTO articles (title, url, url_hash, source, published, summary)
                                   VALUES (?, ?, ?, ?, ?, ?)""",
                                (title, url, uhash, source_name, published, summary),
                            )
                            new_count += 1
                        except sqlite3.IntegrityError:
                            self.stats["skipped"] += 1
                except Exception:
                    self.stats["errors"] += 1
                    logger.exception("Error fetching feed %s", source_name)

            conn.commit()
        finally:
            conn.close()

        return new_count
