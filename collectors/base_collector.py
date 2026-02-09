"""Abstract base collector with rate limiting and error handling."""

import abc
import hashlib
import logging
import time
from datetime import datetime

from config.settings import RATE_LIMIT_SEC

logger = logging.getLogger(__name__)


class BaseCollector(abc.ABC):
    """Base class for all data collectors."""

    name: str = "base"

    def __init__(self, rate_limit: float = RATE_LIMIT_SEC):
        self.rate_limit = rate_limit
        self._last_request_time: float = 0.0
        self.stats = {"collected": 0, "skipped": 0, "errors": 0}

    def _rate_limit_wait(self) -> None:
        """Enforce rate limiting between requests."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self.rate_limit:
            time.sleep(self.rate_limit - elapsed)
        self._last_request_time = time.time()

    @staticmethod
    def url_hash(url: str) -> str:
        """Generate a deterministic hash for deduplication."""
        return hashlib.sha256(url.encode()).hexdigest()[:16]

    @staticmethod
    def parse_date(date_str: str, fmt: str = "%Y-%m-%d") -> datetime:
        """Safely parse a date string, returning utcnow on failure."""
        try:
            return datetime.strptime(date_str, fmt)
        except (ValueError, TypeError):
            return datetime.utcnow()

    @abc.abstractmethod
    def collect(self) -> int:
        """Run the collection process. Returns the count of new records stored."""

    def run(self) -> dict:
        """Execute collection with error handling and return stats."""
        logger.info("Starting %s collector...", self.name)
        start = time.time()
        try:
            count = self.collect()
            self.stats["collected"] = count
        except Exception:
            self.stats["errors"] += 1
            logger.exception("Error in %s collector", self.name)
        elapsed = time.time() - start
        logger.info(
            "%s collector finished: %d collected, %d skipped, %d errors (%.1fs)",
            self.name,
            self.stats["collected"],
            self.stats["skipped"],
            self.stats["errors"],
            elapsed,
        )
        return self.stats
