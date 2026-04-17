"""Stats command — contribution statistics and tracking."""

import click
from rich.console import Console

from oss_copilot.core.github import GitHubClient
from oss_copilot.core.tracker import ContributionTracker
from oss_copilot.utils.display import show_stats_panel, show_pr_status, success, error, info

console = Console()


@click.command("stats")
@click.option("--prs", is_flag=True, help="Show detailed PR list")
@click.option("--export", "-e", help="Export report to file (e.g., report.md)")
@click.option("--limit", "-n", default=20, help="Max PRs to show")
def stats(prs, export, limit):
    """View your contribution statistics.

    Examples:
        oss-copilot stats
        oss-copilot stats --prs
        oss-copilot stats --export report.md
    """
    client = GitHubClient()
    tracker = ContributionTracker(client)

    if not client.username:
        error("GitHub username not configured. Run: oss-copilot config init")
        return

    info(f"Fetching stats for: {client.username}")

    try:
        # Stats summary
        statistics = tracker.get_stats()
        show_stats_panel(statistics)

        # PR details
        if prs:
            console.print()
            pr_details = tracker.get_pr_details(limit=limit)
            show_pr_status(pr_details)

        # Export
        if export:
            report = tracker.export_report(export)
            success(f"Report exported to: {export}")
        else:
            console.print(f"\n[dim]Tip: Use --export report.md to save a full report[/]")

    except Exception as e:
        error(f"Failed to fetch stats: {e}")
