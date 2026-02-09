"""Generate weekly strategic intelligence report."""

import logging
from datetime import datetime, timedelta
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from analysis.claude_client import ClaudeClient
from analysis.summarizer import (
    summarize_news,
    summarize_regulatory,
    summarize_filings,
    summarize_market,
    summarize_research,
    summarize_funding,
    generate_weekly_synthesis,
)
from config.settings import CLAUDE_MODEL_WEEKLY, REPORTS_DIR, TEMPLATES_DIR
from storage.database import get_connection
from storage.queries import (
    get_recent_articles,
    get_recent_filings,
    get_recent_regulatory,
    get_market_snapshot,
    get_recent_papers,
    get_recent_funding,
)

logger = logging.getLogger(__name__)


def _get_weekly_counts() -> dict[str, int]:
    """Get counts of records collected in the last 7 days."""
    conn = get_connection()
    try:
        since = (datetime.utcnow() - timedelta(days=7)).strftime("%Y-%m-%d")
        tables = {
            "articles": "collected_at",
            "filings": "collected_at",
            "regulatory_updates": "collected_at",
            "market_data": "collected_at",
            "papers": "collected_at",
            "funding_deals": "collected_at",
        }
        counts = {}
        for table, date_col in tables.items():
            row = conn.execute(
                f"SELECT COUNT(*) as cnt FROM {table} WHERE {date_col} >= ?",
                (since,),
            ).fetchone()
            counts[table] = row["cnt"]
        return counts
    finally:
        conn.close()


def generate_weekly_report() -> Path:
    """Generate the weekly strategic intelligence report.

    Uses Claude Opus for deeper analysis.

    Returns:
        Path to the generated report file.
    """
    client = ClaudeClient(model=CLAUDE_MODEL_WEEKLY)
    today = datetime.utcnow()
    week_start = (today - timedelta(days=7)).strftime("%Y-%m-%d")
    week_end = today.strftime("%Y-%m-%d")

    logger.info("Generating weekly report for %s to %s", week_start, week_end)

    # Gather week's data
    articles = get_recent_articles(days=7)
    filings = get_recent_filings(days=7)
    regulatory = get_recent_regulatory(days=7)
    market = get_market_snapshot()
    papers = get_recent_papers(days=7)
    funding = get_recent_funding(days=7)

    logger.info(
        "Week data: %d articles, %d filings, %d regulatory, %d market, %d papers, %d funding",
        len(articles), len(filings), len(regulatory), len(market), len(papers), len(funding),
    )

    # Generate section summaries
    summaries = {
        "news": summarize_news(articles, client),
        "regulatory": summarize_regulatory(regulatory, client),
        "filings": summarize_filings(filings, client),
        "market": summarize_market(market, client),
        "research": summarize_research(papers, client),
        "funding": summarize_funding(funding, client),
    }

    # Generate the strategic synthesis (the Opus-powered weekly view)
    weekly_synthesis = generate_weekly_synthesis(summaries, client)

    # Render template
    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))
    template = env.get_template("weekly_report.md.j2")

    content = template.render(
        week_start=week_start,
        week_end=week_end,
        weekly_synthesis=weekly_synthesis,
        weekly_counts=_get_weekly_counts(),
        generated_at=datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        model_used=CLAUDE_MODEL_WEEKLY,
        cost=client.estimate_cost(),
    )

    # Write to file
    output_path = REPORTS_DIR / f"{week_end}_weekly_report.md"
    output_path.write_text(content)
    logger.info("Weekly report written to %s", output_path)

    return output_path
