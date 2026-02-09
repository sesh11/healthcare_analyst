"""CLI interface for the Healthcare Intelligence System."""

import logging
import sys

import click
from rich.console import Console
from rich.table import Table
from rich.logging import RichHandler

from storage.database import init_db

console = Console()


def _setup_logging(verbose: bool = False) -> None:
    """Configure logging with Rich handler."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(console=console, rich_tracebacks=True)],
    )


@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose logging.")
def cli(verbose: bool) -> None:
    """Healthcare Intelligence System — collect, analyze, and brief."""
    _setup_logging(verbose)
    init_db()


@cli.command()
@click.option("--all", "run_all", is_flag=True, help="Run all collectors.")
@click.option("--news", is_flag=True, help="Collect news articles.")
@click.option("--sec", is_flag=True, help="Collect SEC filings.")
@click.option("--market", is_flag=True, help="Collect market data.")
@click.option("--regulatory", is_flag=True, help="Collect regulatory updates.")
@click.option("--research", is_flag=True, help="Collect research papers.")
@click.option("--funding", is_flag=True, help="Collect funding deals.")
def collect(run_all: bool, news: bool, sec: bool, market: bool,
            regulatory: bool, research: bool, funding: bool) -> None:
    """Run data collectors."""
    if not any([run_all, news, sec, market, regulatory, research, funding]):
        console.print("[yellow]No collector specified. Use --all or specify individual collectors.[/yellow]")
        return

    results: dict[str, dict] = {}

    if run_all or news:
        from collectors.news_collector import NewsCollector
        results["news"] = NewsCollector().run()

    if run_all or sec:
        from collectors.sec_collector import SECCollector
        results["sec"] = SECCollector().run()

    if run_all or market:
        from collectors.market_collector import MarketCollector
        results["market"] = MarketCollector().run()

    if run_all or regulatory:
        from collectors.regulatory_collector import RegulatoryCollector
        results["regulatory"] = RegulatoryCollector().run()

    if run_all or research:
        from collectors.research_collector import ResearchCollector
        results["research"] = ResearchCollector().run()

    if run_all or funding:
        from collectors.funding_collector import FundingCollector
        results["funding"] = FundingCollector().run()

    # Display results table
    table = Table(title="Collection Results")
    table.add_column("Collector", style="cyan")
    table.add_column("Collected", style="green")
    table.add_column("Skipped", style="yellow")
    table.add_column("Errors", style="red")

    for name, stats in results.items():
        table.add_row(
            name,
            str(stats.get("collected", 0)),
            str(stats.get("skipped", 0)),
            str(stats.get("errors", 0)),
        )

    console.print(table)


@cli.command()
@click.option("--daily", is_flag=True, help="Generate daily internal brief.")
@click.option("--weekly", is_flag=True, help="Generate weekly strategic report.")
@click.option("--publish", is_flag=True, help="Generate publishable brief (copyright-safe).")
@click.option("--days", default=1, help="Number of days of data to include.")
def brief(daily: bool, weekly: bool, publish: bool, days: int) -> None:
    """Generate intelligence briefs."""
    if not any([daily, weekly, publish]):
        console.print("[yellow]Specify brief type: --daily, --weekly, or --publish[/yellow]")
        return

    if daily:
        from reports.daily_brief import generate_daily_brief
        with console.status("[bold green]Generating daily brief..."):
            path = generate_daily_brief(days=days)
        console.print(f"[green]Daily brief written to:[/green] {path}")

    if weekly:
        from reports.weekly_report import generate_weekly_report
        with console.status("[bold green]Generating weekly report..."):
            path = generate_weekly_report()
        console.print(f"[green]Weekly report written to:[/green] {path}")

    if publish:
        from reports.publishable_brief import generate_publishable_brief
        with console.status("[bold green]Generating publishable brief..."):
            path = generate_publishable_brief(days=days)
        console.print(f"[green]Publishable brief written to:[/green] {path}")


@cli.command()
@click.argument("query")
@click.option("--limit", default=20, help="Max results per source type.")
def search(query: str, limit: int) -> None:
    """Full-text search across all collected data."""
    from storage.queries import search_all

    results = search_all(query, limit=limit)

    total = sum(len(v) for v in results.values())
    if total == 0:
        console.print(f"[yellow]No results found for '{query}'[/yellow]")
        return

    console.print(f"[bold]Found {total} results for '{query}':[/bold]\n")

    for source_type, items in results.items():
        if not items:
            continue

        table = Table(title=source_type.replace("_", " ").title())
        table.add_column("Date", style="dim", width=12)
        table.add_column("Title", style="cyan")
        table.add_column("Source", style="green")

        for item in items:
            date = item.get("published") or item.get("published_date") or ""
            title = item.get("title", "")[:80]
            source = item.get("source") or item.get("agency") or item.get("journal") or ""
            table.add_row(str(date)[:10], title, source)

        console.print(table)
        console.print()


@cli.command()
def status() -> None:
    """Show database collection statistics."""
    from storage.queries import get_collection_stats

    stats = get_collection_stats()

    table = Table(title="Healthcare Intelligence Database")
    table.add_column("Source", style="cyan")
    table.add_column("Total Records", style="green", justify="right")
    table.add_column("Latest Entry", style="yellow")

    for source, data in stats.items():
        table.add_row(
            source.replace("_", " ").title(),
            str(data["total"]),
            str(data["latest"] or "No data"),
        )

    console.print(table)


if __name__ == "__main__":
    cli()
