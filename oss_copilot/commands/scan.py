"""Scan command — discover tractable issues."""

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from oss_copilot.core.github import GitHubClient
from oss_copilot.core.scanner import IssueScanner
from oss_copilot.utils.display import show_issue_table, warning, info

console = Console()


@click.command("scan")
@click.option("--org", "-o", help="Scan all repos in an organization")
@click.option("--repo", "-r", multiple=True, help="Scan specific repos (owner/repo)")
@click.option("--query", "-q", help="Search GitHub for issues matching query")
@click.option("--limit", "-n", default=30, help="Max issues to show")
@click.option("--min-score", default=0, help="Minimum fixability score (0-100)")
@click.option("--labels", help="Filter by labels (comma-separated)")
@click.option("--max-comments", type=int, help="Maximum number of comments")
@click.option("--json-output", is_flag=True, help="Output as JSON")
def scan(org, repo, query, limit, min_score, labels, max_comments, json_output):
    """Scan for tractable open source issues.

    Examples:
        oss-copilot scan --org NousResearch
        oss-copilot scan --repo langchain-ai/langchain --repo microsoft/autogen
        oss-copilot scan --query "good first issue python"
    """
    client = GitHubClient()
    scanner = IssueScanner(client)

    if not any([org, repo, query]):
        warning("Specify --org, --repo, or --query")
        return

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task("Scanning...", total=None)

        try:
            if org:
                info(f"Scanning organization: {org}")
                issues = scanner.scan_org(org, max_issues_per_repo=limit, min_score=min_score)
            elif repo:
                info(f"Scanning {len(repo)} repos...")
                issues = scanner.scan_repos(list(repo), max_issues_per_repo=limit, min_score=min_score)
            elif query:
                info(f"Searching: {query}")
                issues = scanner.search(query, limit=limit, min_score=min_score)
            else:
                issues = []

            progress.update(task, completed=True)

        except Exception as e:
            progress.update(task, completed=True)
            console.print(f"[red]Error: {e}[/]")
            return

    # Apply filters
    if labels:
        label_list = [l.strip().lower() for l in labels.split(",")]
        issues = [i for i in issues if any(l.lower() in label_list for l in i.get("labels", []))]

    if max_comments is not None:
        issues = [i for i in issues if i.get("comments", 0) <= max_comments]

    # Output
    if not issues:
        warning("No issues found matching criteria")
        return

    if json_output:
        import json
        console.print(json.dumps(issues[:limit], indent=2))
    else:
        show_issue_table(issues[:limit])
        console.print(f"\n[bold]{len(issues[:limit])}[/] issues found (min score: {min_score})")
