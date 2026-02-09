"""Generate copyright-safe publishable brief for Substack/LinkedIn."""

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
    generate_publishable_analysis,
)
from config.settings import CLAUDE_MODEL_DAILY, REPORTS_DIR, TEMPLATES_DIR
from storage.queries import (
    get_recent_articles,
    get_recent_filings,
    get_recent_regulatory,
    get_market_snapshot,
    get_recent_papers,
    get_recent_funding,
)

logger = logging.getLogger(__name__)


def _gather_source_links(
    articles: list[dict],
    filings: list[dict],
    regulatory: list[dict],
    papers: list[dict],
    funding: list[dict],
) -> list[dict]:
    """Collect source links for attribution in the publishable version."""
    links = []

    for a in articles[:10]:
        links.append({"title": a["title"], "url": a["url"], "type": "news"})
    for f in filings[:5]:
        links.append({"title": f"{f['company']} {f['filing_type']}", "url": f["url"], "type": "filing"})
    for r in regulatory[:5]:
        links.append({"title": r["title"], "url": r["url"], "type": "regulatory"})
    for p in papers[:5]:
        links.append({"title": p["title"], "url": p["url"], "type": "research"})
    for d in funding[:5]:
        links.append({"title": d["headline"], "url": d["url"], "type": "funding"})

    return links


def generate_publishable_brief(days: int = 1) -> Path:
    """Generate a copyright-safe publishable brief.

    Args:
        days: Number of days of data to include.

    Returns:
        Path to the generated report file.
    """
    client = ClaudeClient(model=CLAUDE_MODEL_DAILY)
    today = datetime.utcnow().strftime("%Y-%m-%d")

    logger.info("Generating publishable brief for %s", today)

    # Gather data
    articles = get_recent_articles(days=days)
    filings = get_recent_filings(days=max(days, 7))
    regulatory = get_recent_regulatory(days=max(days, 7))
    market = get_market_snapshot()
    papers = get_recent_papers(days=max(days, 7))
    funding = get_recent_funding(days=max(days, 7))

    # Generate internal summaries first (these feed the publishable analysis)
    summaries = {
        "news": summarize_news(articles, client),
        "regulatory": summarize_regulatory(regulatory, client),
        "filings": summarize_filings(filings, client),
        "market": summarize_market(market, client),
        "research": summarize_research(papers, client),
        "funding": summarize_funding(funding, client),
    }

    # Gather source links for attribution
    source_links = _gather_source_links(articles, filings, regulatory, papers, funding)

    # Generate the publishable version (original analysis only)
    publishable_content = generate_publishable_analysis(summaries, source_links, client)

    # Render template
    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))
    template = env.get_template("publishable_brief.md.j2")

    content = template.render(
        date=today,
        publishable_content=publishable_content,
    )

    # Write to file
    output_path = REPORTS_DIR / f"{today}_publishable.md"
    output_path.write_text(content)
    logger.info("Publishable brief written to %s", output_path)

    return output_path
