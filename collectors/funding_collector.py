"""Collect healthcare funding/VC deal news from RSS feeds."""

import logging
import re
import sqlite3
from datetime import datetime
from time import mktime

import feedparser

from collectors.base_collector import BaseCollector
from config.settings import MAX_ARTICLES_PER_FEED, RATE_LIMIT_RSS
from config.sources import FUNDING_RSS_FEEDS
from storage.database import get_connection, init_db

logger = logging.getLogger(__name__)

# Patterns for extracting deal info from headlines
AMOUNT_PATTERN = re.compile(r"\$[\d,.]+\s*[BMK](?:illion)?", re.IGNORECASE)
ROUND_PATTERN = re.compile(
    r"(Series\s+[A-Z]|Seed|Pre-Seed|Growth|Bridge|IPO|SPAC|Debt|Grant)",
    re.IGNORECASE,
)
HEALTH_KEYWORDS = [
    "health", "medical", "clinical", "pharma", "biotech", "hospital",
    "patient", "care", "diagnostic", "therapeutic", "genomic", "telemedicine",
    "telehealth", "AI", "EHR", "EMR", "FHIR",
]


class FundingCollector(BaseCollector):
    """Collects healthcare funding/VC news from RSS feeds."""

    name = "funding"

    def __init__(self):
        super().__init__(rate_limit=RATE_LIMIT_RSS)

    def _is_health_related(self, title: str, summary: str) -> bool:
        """Check if an article is healthcare-related."""
        text = (title + " " + summary).lower()
        return any(kw.lower() in text for kw in HEALTH_KEYWORDS)

    def _extract_amount(self, text: str) -> str:
        """Extract funding amount from text."""
        match = AMOUNT_PATTERN.search(text)
        return match.group(0) if match else ""

    def _extract_round(self, text: str) -> str:
        """Extract round type from text."""
        match = ROUND_PATTERN.search(text)
        return match.group(0) if match else ""

    def _extract_company(self, title: str) -> str:
        """Best-effort company name extraction from headline."""
        # Common patterns: "CompanyName raises $X", "CompanyName lands $X"
        patterns = [
            r"^([A-Z][\w\s&.]+?)\s+(?:raises|lands|nabs|closes|secures|gets|bags|scores|announces)",
            r"^([A-Z][\w\s&.]+?),\s",
        ]
        for pat in patterns:
            match = re.match(pat, title)
            if match:
                return match.group(1).strip()
        return title.split(":")[0].strip()[:80]

    def _parse_entry_date(self, entry: feedparser.FeedParserDict) -> str:
        """Extract published date from feed entry."""
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            return datetime.fromtimestamp(mktime(entry.published_parsed)).strftime("%Y-%m-%d %H:%M:%S")
        if hasattr(entry, "updated_parsed") and entry.updated_parsed:
            return datetime.fromtimestamp(mktime(entry.updated_parsed)).strftime("%Y-%m-%d %H:%M:%S")
        return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

    def collect(self) -> int:
        """Fetch funding RSS feeds and store healthcare-related deals."""
        init_db()
        conn = get_connection()
        new_count = 0

        try:
            for source_name, feed_url in FUNDING_RSS_FEEDS.items():
                self._rate_limit_wait()
                try:
                    feed = feedparser.parse(feed_url)
                    entries = feed.entries[:MAX_ARTICLES_PER_FEED]
                    logger.info("Fetched %d entries from %s", len(entries), source_name)

                    for entry in entries:
                        url = entry.get("link", "")
                        if not url:
                            continue

                        title = entry.get("title", "").strip()
                        summary = entry.get("summary", "").strip()[:2000]

                        # Filter to healthcare-related deals
                        if not self._is_health_related(title, summary):
                            self.stats["skipped"] += 1
                            continue

                        published = self._parse_entry_date(entry)
                        combined = title + " " + summary
                        amount = self._extract_amount(combined)
                        round_type = self._extract_round(combined)
                        company = self._extract_company(title)

                        try:
                            conn.execute(
                                """INSERT INTO funding_deals
                                   (company, amount, round_type, headline, url, source, published)
                                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                                (company, amount, round_type, title, url, source_name, published),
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
