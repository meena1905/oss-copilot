"""Dashboard command — interactive terminal dashboard."""

import click
from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
import time

from oss_copilot.core.github import GitHubClient
from oss_copilot.core.tracker import ContributionTracker

console = Console()


@click.command("dashboard")
@click.option("--refresh", default=60, help="Refresh interval in seconds")
def dashboard(refresh):
    """Launch interactive contribution dashboard.

    Shows real-time stats, open PRs, and activity feed.

    Examples:
        oss-copilot dashboard
        oss-copilot dashboard --refresh 30
    """
    client = GitHubClient()
    tracker = ContributionTracker(client)

    if not client.username:
        console.print("[red]GitHub username not configured. Run: oss-copilot config init[/]")
        return

    console.print("[bold cyan]Starting dashboard... (Ctrl+C to exit)[/]\n")

    try:
        with Live(console=console, refresh_per_second=1) as live:
            while True:
                layout = _build_dashboard(tracker, client.username)
                live.update(layout)
                time.sleep(refresh)
    except KeyboardInterrupt:
        console.print("\n[bold cyan]Dashboard closed[/]")


def _build_dashboard(tracker: ContributionTracker, username: str) -> Layout:
    """Build the dashboard layout."""
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="body"),
        Layout(name="footer", size=3),
    )

    # Header
    header_text = Text(f"  oss-copilot | {username}  ", style="bold cyan")
    layout["header"].update(Panel(header_text, border_style="cyan"))

    # Body
    layout["body"].split_row(
        Layout(name="stats", ratio=1),
        Layout(name="prs", ratio=2),
    )

    try:
        stats = tracker.get_stats()
        prs = tracker.get_pr_details(limit=10)
    except Exception:
        stats = {"total": 0, "open_prs": 0, "merged_prs": 0, "streak": 0}
        prs = []

    # Stats panel
    stats_table = Table(title="Contribution Stats", show_header=False, expand=True)
    stats_table.add_column("Metric", style="cyan")
    stats_table.add_column("Value", style="white", justify="right")
    stats_table.add_row("Total PRs", str(stats.get("total", 0)))
    stats_table.add_row("Open PRs", str(stats.get("open_prs", 0)))
    stats_table.add_row("Merged PRs", str(stats.get("merged_prs", 0)))
    stats_table.add_row("Streak", f"{stats.get('streak', 0)} days")
    stats_table.add_row("This Week", str(stats.get("this_week", 0)))
    stats_table.add_row("This Month", str(stats.get("this_month", 0)))
    layout["stats"].update(Panel(stats_table, border_style="green"))

    # PRs panel
    pr_table = Table(title="Recent PRs", expand=True)
    pr_table.add_column("Status", width=8)
    pr_table.add_column("Repo", style="cyan")
    pr_table.add_column("Title", style="white")
    pr_table.add_column("Date", style="dim")

    for pr in prs[:8]:
        if pr.get("merged"):
            status = "[purple]Merged[/]"
        elif pr.get("state") == "open":
            status = "[green]Open[/]"
        else:
            status = "[red]Closed[/]"
        pr_table.add_row(
            status,
            pr.get("repo", "")[:20],
            pr.get("title", "")[:40],
            pr.get("created_at", "")[:10],
        )

    layout["prs"].update(Panel(pr_table, border_style="blue"))

    # Footer
    import datetime
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    footer = Text(f"  Last updated: {now}  |  Refresh: 60s  |  Ctrl+C to exit", style="dim")
    layout["footer"].update(Panel(footer, border_style="dim"))

    return layout
