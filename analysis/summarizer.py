"""Summarization prompts and logic for each content type."""

import logging
from datetime import datetime

from analysis.claude_client import ClaudeClient

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a senior healthcare industry analyst producing intelligence briefs
for healthcare operators, investors, product managers, and consultants. You track the full
landscape: payers, providers, health AI, EMRs, regulatory shifts, capital flows, government
policy, and workforce trends.

Your analysis should be:
- Concise but substantive — every sentence should carry signal
- Forward-looking — connect today's events to future implications
- Cross-domain — link regulatory, market, and technology developments
- Actionable — highlight what matters for decision-makers"""


def summarize_news(articles: list[dict], client: ClaudeClient) -> str:
    """Summarize today's news articles into key themes."""
    if not articles:
        return "No news articles collected for this period."

    articles_text = "\n\n".join(
        f"**{a['source']}**: {a['title']}\n{a.get('summary', '')[:300]}"
        for a in articles[:30]
    )

    prompt = f"""Analyze these healthcare news articles from today and produce a concise briefing:

{articles_text}

Structure your analysis as:
1. **Top Stories** (3-5 most significant developments, with why they matter)
2. **Health AI & Technology** (any AI, EMR, interoperability developments)
3. **Market & Business Moves** (M&A, partnerships, earnings)
4. **Policy & Regulatory** (government action, new rules, legislation)
5. **Signals to Watch** (emerging trends, early indicators)

Be direct. Skip fluff. Connect dots across stories where relevant."""

    return client.analyze(prompt, system=SYSTEM_PROMPT, content_type="news_summary")


def summarize_regulatory(updates: list[dict], client: ClaudeClient) -> str:
    """Summarize regulatory updates into actionable intelligence."""
    if not updates:
        return "No regulatory updates collected for this period."

    reg_text = "\n\n".join(
        f"**{u['agency']}** ({u['document_type']}): {u['title']}\n{u.get('abstract', '')[:400]}"
        for u in updates[:20]
    )

    prompt = f"""Analyze these federal regulatory updates relevant to healthcare:

{reg_text}

Produce a regulatory intelligence briefing:
1. **Critical Actions** — Rules/notices with immediate compliance implications
2. **AI & Technology Impact** — How these affect health AI deployment, FHIR/interoperability, EHR vendors
3. **Payment & Reimbursement** — CMS payment changes, CPT code implications
4. **Privacy & Security** — HIPAA, data protection developments
5. **Timeline & Deadlines** — Key compliance dates to track

Focus on practical implications for healthcare organizations and technology vendors."""

    return client.analyze(prompt, system=SYSTEM_PROMPT, content_type="regulatory_summary")


def summarize_filings(filings: list[dict], client: ClaudeClient) -> str:
    """Summarize SEC filings for tracked companies."""
    if not filings:
        return "No new SEC filings for tracked companies."

    filings_text = "\n\n".join(
        f"**{f['company']}** ({f['ticker']}) — {f['filing_type']} filed {f['filed_date']}\n{f.get('description', '')[:300]}"
        for f in filings[:15]
    )

    prompt = f"""Analyze these SEC filings from tracked healthcare companies:

{filings_text}

Highlight:
1. **Key Disclosures** — Material information, risk factors, strategic shifts
2. **AI & Technology Mentions** — Any AI strategy, technology investment, digital transformation
3. **Financial Signals** — Revenue trends, margin changes, guidance updates
4. **Competitive Implications** — What these filings reveal about market dynamics"""

    return client.analyze(prompt, system=SYSTEM_PROMPT, content_type="filings_summary")


def summarize_market(market_data: list[dict], client: ClaudeClient) -> str:
    """Summarize market movements for tracked tickers."""
    if not market_data:
        return "No market data available for this period."

    # Sort by absolute change percentage
    sorted_data = sorted(market_data, key=lambda x: abs(x.get("change_pct", 0)), reverse=True)

    market_text = "\n".join(
        f"{d['ticker']}: ${d['close']:.2f} ({d['change_pct']:+.2f}%) vol={d['volume']:,}"
        for d in sorted_data[:25]
    )

    prompt = f"""Analyze today's market performance for these tracked healthcare stocks:

{market_text}

Produce a market pulse:
1. **Notable Movers** — Stocks with significant movement and likely catalysts
2. **Sector Trends** — Payer vs provider vs health AI vs digital health performance
3. **Signals** — What the market is telling us about healthcare sector sentiment"""

    return client.analyze(prompt, system=SYSTEM_PROMPT, content_type="market_summary")


def summarize_research(papers: list[dict], client: ClaudeClient) -> str:
    """Summarize recent AI-in-healthcare research papers."""
    if not papers:
        return "No new research papers collected for this period."

    papers_text = "\n\n".join(
        f"**{p['title']}** ({p['journal']})\nAuthors: {p.get('authors', 'N/A')}\n{p.get('abstract', '')[:400]}"
        for p in papers[:15]
    )

    prompt = f"""Analyze these recent AI-in-healthcare research papers:

{papers_text}

Produce a research intelligence briefing:
1. **Breakthrough Findings** — Most significant results and what they mean for clinical practice
2. **Methodology Trends** — What AI approaches are being applied (LLMs, computer vision, etc.)
3. **Clinical Applications** — Which specialties and use cases are seeing the most progress
4. **Commercialization Potential** — Papers with clear paths to product/deployment"""

    return client.analyze(prompt, system=SYSTEM_PROMPT, content_type="research_summary")


def summarize_funding(deals: list[dict], client: ClaudeClient) -> str:
    """Summarize healthcare funding and VC activity."""
    if not deals:
        return "No healthcare funding deals collected for this period."

    deals_text = "\n\n".join(
        f"**{d['company']}**: {d['headline']}\nAmount: {d.get('amount', 'N/A')} | Round: {d.get('round_type', 'N/A')}"
        for d in deals[:15]
    )

    prompt = f"""Analyze these recent healthcare funding deals:

{deals_text}

Produce a funding intelligence briefing:
1. **Biggest Deals** — Largest rounds and what they're building
2. **Investment Themes** — Where VC capital is flowing (AI, VBC, digital health, etc.)
3. **Stage Distribution** — Early vs. growth stage activity
4. **Strategic Implications** — What this capital deployment means for the market"""

    return client.analyze(prompt, system=SYSTEM_PROMPT, content_type="funding_summary")


def generate_weekly_synthesis(
    all_summaries: dict[str, str],
    client: ClaudeClient,
) -> str:
    """Generate a weekly strategic synthesis across all data sources."""
    combined = "\n\n---\n\n".join(
        f"## {section.replace('_', ' ').title()}\n\n{content}"
        for section, content in all_summaries.items()
    )

    prompt = f"""Based on this week's intelligence across all healthcare data sources, produce a
strategic weekly report:

{combined}

Structure as:
1. **Executive Summary** (3-5 bullet points of the week's most important developments)
2. **Health AI Landscape** — Key moves in clinical AI, ambient, RCM, administrative
3. **Regulatory Environment** — Government actions, compliance deadlines, policy shifts
4. **Market Intelligence** — Stock performance patterns, earnings highlights, M&A
5. **Capital Flows** — Where investors are placing bets, what it signals
6. **Research Frontiers** — Most impactful new research, commercialization signals
7. **Strategic Outlook** — What to watch next week, emerging risks and opportunities

This is a strategic document for healthcare executives and investors. Be substantive and forward-looking."""

    return client.analyze(
        prompt,
        system=SYSTEM_PROMPT,
        content_type="weekly_synthesis",
        max_tokens=6000,
    )


def generate_publishable_analysis(
    all_summaries: dict[str, str],
    source_links: list[dict],
    client: ClaudeClient,
) -> str:
    """Generate copyright-safe publishable analysis for Substack/LinkedIn.

    This version:
    - Contains only original analysis (no direct quotes from copyrighted sources)
    - References SEC filings and Federal Register docs freely (public domain)
    - Includes source hyperlinks for attribution
    - Frames everything as original commentary
    """
    combined = "\n\n---\n\n".join(
        f"## {section.replace('_', ' ').title()}\n\n{content}"
        for section, content in all_summaries.items()
    )

    links_text = "\n".join(
        f"- [{s.get('title', 'Source')}]({s['url']})"
        for s in source_links[:30]
    )

    prompt = f"""Based on this intelligence, produce an **original analysis piece** suitable for
publication on Substack or LinkedIn.

SOURCE INTELLIGENCE:
{combined}

AVAILABLE SOURCE LINKS:
{links_text}

CRITICAL COPYRIGHT REQUIREMENTS:
- Write ONLY original analysis and commentary — NO quotes from news articles
- You MAY quote directly from SEC filings and Federal Register documents (public domain)
- You MAY cite factual stock data (not copyrightable)
- Frame all news references as "according to reports" with hyperlinks
- Include a Sources section at the end with hyperlinks to originals

STRUCTURE:
1. **Headline** — Compelling, specific, forward-looking
2. **Opening** — The most important development and why it matters (2-3 paragraphs)
3. **Analysis sections** — 3-4 themed sections with original insight
4. **What to Watch** — Forward-looking items
5. **Sources** — Hyperlinked list

Write in a knowledgeable but accessible tone. This should read as expert analysis, not a news roundup."""

    return client.analyze(
        prompt,
        system=SYSTEM_PROMPT,
        content_type="publishable_analysis",
        max_tokens=5000,
    )
