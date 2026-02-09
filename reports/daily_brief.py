"""Generate internal daily intelligence brief."""

import logging
from datetime import datetime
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
)
from config.settings import CLAUDE_MODEL_DAILY, REPORTS_DIR, TEMPLATES_DIR
from storage.queries import (
    get_recent_articles,
    get_recent_filings,
    get_recent_regulatory,
    get_market_snapshot,
    get_recent_papers,
    get_recent_funding,
    get_collection_stats,
)

logger = logging.getLogger(__name__)


def generate_daily_brief(days: int = 1) -> Path:
    """Generate the internal daily intelligence brief.

    Args:
        days: Number of days of data to include (default 1).

    Returns:
        Path to the generated report file.
    """
    client = ClaudeClient(model=CLAUDE_MODEL_DAILY)
    today = datetime.utcnow().strftime("%Y-%m-%d")

    logger.info("Generating daily brief for %s", today)

    # Gather data
    articles = get_recent_articles(days=days)
    filings = get_recent_filings(days=max(days, 7))
    regulatory = get_recent_regulatory(days=max(days, 7))
    market = get_market_snapshot()
    papers = get_recent_papers(days=max(days, 7))
    funding = get_recent_funding(days=max(days, 7))

    logger.info(
        "Data: %d articles, %d filings, %d regulatory, %d market, %d papers, %d funding",
        len(articles), len(filings), len(regulatory), len(market), len(papers), len(funding),
    )

    # Generate summaries
    news_summary = summarize_news(articles, client)
    regulatory_summary = summarize_regulatory(regulatory, client)
    filings_summary = summarize_filings(filings, client)
    market_summary = summarize_market(market, client)
    research_summary = summarize_research(papers, client)
    funding_summary = summarize_funding(funding, client)

    # Render template
    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))
    template = env.get_template("daily_brief.md.j2")

    content = template.render(
        date=today,
        market_summary=market_summary,
        news_summary=news_summary,
        regulatory_summary=regulatory_summary,
        filings_summary=filings_summary,
        research_summary=research_summary,
        funding_summary=funding_summary,
        collection_stats=get_collection_stats(),
        generated_at=datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        model_used=CLAUDE_MODEL_DAILY,
        cost=client.estimate_cost(),
    )

    # Write to file
    output_path = REPORTS_DIR / f"{today}_daily_brief.md"
    output_path.write_text(content)
    logger.info("Daily brief written to %s", output_path)

    return output_path
