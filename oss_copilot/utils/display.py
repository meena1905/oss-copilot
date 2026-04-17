"""Rich terminal display utilities."""

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.text import Text

console = Console()


def success(msg: str):
    console.print(f"[bold green]✓[/] {msg}")


def error(msg: str):
    console.print(f"[bold red]✗[/] {msg}")


def warning(msg: str):
    console.print(f"[bold yellow]⚠[/] {msg}")


def info(msg: str):
    console.print(f"[bold blue]ℹ[/] {msg}")


def header(title: str):
    console.print()
    console.print(Panel(title, border_style="cyan", expand=False))


def show_issue_table(issues: list[dict]):
    """Display issues as a formatted table."""
    table = Table(title="Issues Found", show_lines=True)
    table.add_column("#", style="dim", width=6)
    table.add_column("Score", justify="center", width=6)
    table.add_column("Repository", style="cyan")
    table.add_column("Title", style="white")
    table.add_column("Labels", style="magenta")
    table.add_column("Comments", justify="center", width=8)

    for i, issue in enumerate(issues, 1):
        score = issue.get("fixability_score", 0)
        score_color = "green" if score >= 70 else "yellow" if score >= 40 else "red"
        labels = ", ".join(issue.get("labels", [])[:3])

        table.add_row(
            str(i),
            f"[{score_color}]{score}[/]",
            issue.get("repo", ""),
            issue.get("title", "")[:60],
            labels,
            str(issue.get("comments", 0)),
        )

    console.print(table)


def show_stats_panel(stats: dict):
    """Display contribution statistics."""
    table = Table(title="Contribution Statistics", show_header=False)
    table.add_column("Metric", style="bold cyan")
    table.add_column("Value", style="white")

    table.add_row("Total Contributions", str(stats.get("total", 0)))
    table.add_row("Open PRs", str(stats.get("open_prs", 0)))
    table.add_row("Merged PRs", str(stats.get("merged_prs", 0)))
    table.add_row("Issues Fixed", str(stats.get("issues_fixed", 0)))
    table.add_row("Repos Contributed", str(stats.get("repos", 0)))
    table.add_row("Current Streak", f"{stats.get('streak', 0)} days")
    table.add_row("This Week", str(stats.get("this_week", 0)))
    table.add_row("This Month", str(stats.get("this_month", 0)))

    console.print(table)


def show_pr_status(prs: list[dict]):
    """Display PR status list."""
    table = Table(title="Pull Requests")
    table.add_column("Status", width=8)
    table.add_column("Repository", style="cyan")
    table.add_column("Title", style="white")
    table.add_column("Created", style="dim")
    table.add_column("URL", style="blue")

    for pr in prs:
        state = pr.get("state", "open")
        merged = pr.get("merged", False)
        if merged:
            status = "[bold purple]MERGED[/]"
        elif state == "open":
            status = "[bold green]OPEN[/]"
        else:
            status = "[bold red]CLOSED[/]"

        table.add_row(
            status,
            pr.get("repo", ""),
            pr.get("title", "")[:50],
            pr.get("created_at", "")[:10],
            pr.get("url", ""),
        )

    console.print(table)


def spinner(text: str = "Working..."):
    """Create a progress spinner context manager."""
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    )


def show_markdown(text: str):
    """Render markdown text in terminal."""
    console.print(Markdown(text))
