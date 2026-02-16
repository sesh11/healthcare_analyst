"""Collect AI-in-healthcare research papers from PubMed."""

import logging
import sqlite3
from datetime import datetime

from collectors.base_collector import BaseCollector
from config.settings import NCBI_EMAIL, PUBMED_MAX_RESULTS
from config.sources import PUBMED_SEARCH_QUERIES
from storage.database import get_connection, init_db

logger = logging.getLogger(__name__)


class ResearchCollector(BaseCollector):
    """Collects research papers from PubMed via Biopython Entrez."""

    name = "research"

    def collect(self) -> int:
        """Search PubMed for AI+healthcare papers and store new results."""
        try:
            from Bio import Entrez
        except ImportError:
            logger.error("biopython not installed. Run: pip install biopython")
            return 0

        if not NCBI_EMAIL:
            logger.error("NCBI_EMAIL not set in .env — required by NCBI Entrez API")
            return 0
        Entrez.email = NCBI_EMAIL

        init_db()
        conn = get_connection()
        new_count = 0

        try:
            for query in PUBMED_SEARCH_QUERIES:
                self._rate_limit_wait()
                try:
                    # Search for PMIDs
                    search_handle = Entrez.esearch(
                        db="pubmed",
                        term=query,
                        retmax=PUBMED_MAX_RESULTS,
                        sort="date",
                        datetype="edat",
                        reldate=30,  # Last 30 days
                    )
                    search_results = Entrez.read(search_handle)
                    search_handle.close()

                    pmids = search_results.get("IdList", [])
                    if not pmids:
                        continue

                    logger.info("Found %d papers for query: %s", len(pmids), query[:50])

                    # Fetch full records
                    self._rate_limit_wait()
                    fetch_handle = Entrez.efetch(
                        db="pubmed",
                        id=",".join(pmids),
                        rettype="xml",
                        retmode="xml",
                    )
                    records = Entrez.read(fetch_handle)
                    fetch_handle.close()

                    for article in records.get("PubmedArticle", []):
                        try:
                            medline = article.get("MedlineCitation", {})
                            article_data = medline.get("Article", {})
                            pmid = str(medline.get("PMID", ""))

                            title = str(article_data.get("ArticleTitle", ""))

                            # Extract authors
                            author_list = article_data.get("AuthorList", [])
                            authors = ", ".join(
                                f"{a.get('LastName', '')} {a.get('Initials', '')}"
                                for a in author_list[:5]
                                if isinstance(a, dict)
                            )
                            if len(author_list) > 5:
                                authors += " et al."

                            # Extract journal
                            journal_info = article_data.get("Journal", {})
                            journal = str(journal_info.get("Title", ""))

                            # Extract abstract
                            abstract_parts = article_data.get("Abstract", {}).get("AbstractText", [])
                            abstract = " ".join(str(p) for p in abstract_parts)[:3000]

                            # Extract date
                            pub_date = article_data.get("Journal", {}).get("JournalIssue", {}).get("PubDate", {})
                            year = pub_date.get("Year", str(datetime.utcnow().year))
                            month = pub_date.get("Month", "01")
                            day = pub_date.get("Day", "01")
                            # Month might be abbreviated name
                            try:
                                if not month.isdigit():
                                    month_dt = datetime.strptime(month, "%b")
                                    month = str(month_dt.month).zfill(2)
                                published_date = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                            except (ValueError, AttributeError):
                                published_date = f"{year}-01-01"

                            # Extract DOI
                            doi = ""
                            for id_obj in article_data.get("ELocationID", []):
                                if hasattr(id_obj, "attributes") and id_obj.attributes.get("EIdType") == "doi":
                                    doi = str(id_obj)
                                    break

                            url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"

                            try:
                                conn.execute(
                                    """INSERT INTO papers
                                       (title, authors, journal, published_date, pmid, abstract, doi, url)
                                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                                    (title, authors, journal, published_date, pmid, abstract, doi, url),
                                )
                                new_count += 1
                            except sqlite3.IntegrityError:
                                self.stats["skipped"] += 1

                        except Exception:
                            self.stats["errors"] += 1
                            logger.exception("Error parsing PubMed article")

                except Exception:
                    self.stats["errors"] += 1
                    logger.exception("Error searching PubMed for '%s'", query[:50])

            conn.commit()
        finally:
            conn.close()

        return new_count
