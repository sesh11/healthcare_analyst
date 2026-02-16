"""Collect SEC EDGAR filings for tracked healthcare companies."""

import logging
import sqlite3
from datetime import datetime

from collectors.base_collector import BaseCollector
from config.settings import MAX_FILINGS_PER_TICKER
from config.sources import SEC_FILING_TYPES
from config.watchlist import get_entities_with_cik
from storage.database import get_connection, init_db

logger = logging.getLogger(__name__)


class SECCollector(BaseCollector):
    """Collects SEC filings via edgartools for tracked tickers."""

    name = "sec"

    def collect(self) -> int:
        """Fetch recent filings for all tracked companies with CIKs."""
        try:
            from edgar import set_identity, Company
            from config.settings import SEC_USER_AGENT
            if not SEC_USER_AGENT:
                logger.error("SEC_USER_AGENT not set in .env — required by SEC EDGAR fair access policy")
                return 0
            set_identity(SEC_USER_AGENT)
        except ImportError:
            logger.error("edgartools not installed. Run: pip install edgartools")
            return 0

        init_db()
        conn = get_connection()
        new_count = 0

        try:
            entities = get_entities_with_cik()
            for entity in entities:
                self._rate_limit_wait()
                try:
                    company = Company(entity.ticker)
                    filings = company.get_filings()

                    # Filter to our target filing types and limit count
                    count = 0
                    for filing in filings:
                        if count >= MAX_FILINGS_PER_TICKER:
                            break
                        if filing.form not in SEC_FILING_TYPES:
                            continue

                        filed_date = filing.filing_date.strftime("%Y-%m-%d") if hasattr(filing.filing_date, 'strftime') else str(filing.filing_date)
                        accession = str(filing.accession_no) if hasattr(filing, 'accession_no') else ""
                        url = f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={entity.cik}&type={filing.form}"

                        try:
                            conn.execute(
                                """INSERT INTO filings
                                   (company, ticker, filing_type, filed_date, url, description, cik, accession_number)
                                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                                (
                                    entity.name,
                                    entity.ticker or "",
                                    filing.form,
                                    filed_date,
                                    url,
                                    str(filing),
                                    entity.cik or "",
                                    accession,
                                ),
                            )
                            new_count += 1
                            count += 1
                        except sqlite3.IntegrityError:
                            self.stats["skipped"] += 1

                    logger.info("Processed %s (%s): %d filings", entity.name, entity.ticker, count)

                except Exception:
                    self.stats["errors"] += 1
                    logger.exception("Error fetching filings for %s", entity.name)

            conn.commit()
        finally:
            conn.close()

        return new_count
