"""Collect regulatory updates from the Federal Register API."""

import logging
import sqlite3
from datetime import datetime, timedelta

import requests

from collectors.base_collector import BaseCollector
from config.sources import (
    FEDERAL_REGISTER_AGENCIES,
    FEDERAL_REGISTER_BASE_URL,
    FEDERAL_REGISTER_SEARCH_TERMS,
)
from storage.database import get_connection, init_db

logger = logging.getLogger(__name__)


class RegulatoryCollector(BaseCollector):
    """Collects healthcare regulatory updates from the Federal Register API."""

    name = "regulatory"

    def _fetch_by_agency(self, conn: sqlite3.Connection) -> int:
        """Fetch recent documents by agency."""
        new_count = 0
        since = (datetime.utcnow() - timedelta(days=30)).strftime("%Y-%m-%d")

        for agency_slug in FEDERAL_REGISTER_AGENCIES:
            self._rate_limit_wait()
            try:
                url = f"{FEDERAL_REGISTER_BASE_URL}/documents.json"
                params = {
                    "conditions[agencies][]": agency_slug,
                    "conditions[publication_date][gte]": since,
                    "per_page": 20,
                    "order": "newest",
                    "fields[]": [
                        "title", "abstract", "document_number",
                        "html_url", "publication_date", "type", "agencies",
                    ],
                }
                resp = requests.get(url, params=params, timeout=30)
                resp.raise_for_status()
                data = resp.json()

                for doc in data.get("results", []):
                    doc_url = doc.get("html_url", "")
                    if not doc_url:
                        continue

                    agency_names = ", ".join(
                        a.get("name", "") for a in doc.get("agencies", [])
                    )

                    try:
                        conn.execute(
                            """INSERT INTO regulatory_updates
                               (title, agency, document_type, published_date, url, abstract, federal_register_number)
                               VALUES (?, ?, ?, ?, ?, ?, ?)""",
                            (
                                doc.get("title", ""),
                                agency_names or agency_slug,
                                doc.get("type", ""),
                                doc.get("publication_date", ""),
                                doc_url,
                                (doc.get("abstract") or "")[:3000],
                                doc.get("document_number", ""),
                            ),
                        )
                        new_count += 1
                    except sqlite3.IntegrityError:
                        self.stats["skipped"] += 1

                logger.info("Fetched %d documents from %s", len(data.get("results", [])), agency_slug)

            except Exception:
                self.stats["errors"] += 1
                logger.exception("Error fetching from agency %s", agency_slug)

        return new_count

    def _fetch_by_search(self, conn: sqlite3.Connection) -> int:
        """Fetch documents matching healthcare AI search terms."""
        new_count = 0
        since = (datetime.utcnow() - timedelta(days=30)).strftime("%Y-%m-%d")

        for term in FEDERAL_REGISTER_SEARCH_TERMS:
            self._rate_limit_wait()
            try:
                url = f"{FEDERAL_REGISTER_BASE_URL}/documents.json"
                params = {
                    "conditions[term]": term,
                    "conditions[publication_date][gte]": since,
                    "per_page": 10,
                    "order": "newest",
                    "fields[]": [
                        "title", "abstract", "document_number",
                        "html_url", "publication_date", "type", "agencies",
                    ],
                }
                resp = requests.get(url, params=params, timeout=30)
                resp.raise_for_status()
                data = resp.json()

                for doc in data.get("results", []):
                    doc_url = doc.get("html_url", "")
                    if not doc_url:
                        continue

                    agency_names = ", ".join(
                        a.get("name", "") for a in doc.get("agencies", [])
                    )

                    try:
                        conn.execute(
                            """INSERT INTO regulatory_updates
                               (title, agency, document_type, published_date, url, abstract, federal_register_number)
                               VALUES (?, ?, ?, ?, ?, ?, ?)""",
                            (
                                doc.get("title", ""),
                                agency_names,
                                doc.get("type", ""),
                                doc.get("publication_date", ""),
                                doc_url,
                                (doc.get("abstract") or "")[:3000],
                                doc.get("document_number", ""),
                            ),
                        )
                        new_count += 1
                    except sqlite3.IntegrityError:
                        self.stats["skipped"] += 1

            except Exception:
                self.stats["errors"] += 1
                logger.exception("Error searching for '%s'", term)

        return new_count

    def collect(self) -> int:
        """Fetch regulatory updates by agency and search terms."""
        init_db()
        conn = get_connection()
        new_count = 0

        try:
            new_count += self._fetch_by_agency(conn)
            new_count += self._fetch_by_search(conn)
            conn.commit()
        finally:
            conn.close()

        return new_count
