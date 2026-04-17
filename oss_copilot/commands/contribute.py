"""Contribute command — one-command scan + fix + PR workflow."""

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Confirm, IntPrompt

from oss_copilot.core.github import GitHubClient
from oss_copilot.core.scanner import IssueScanner
from oss_copilot.core.workflow import ContributionWorkflow
from oss_copilot.utils.display import show_issue_table, success, error, info, warning

console = Console()


@click.command("contribute")
@click.option("--org", "-o", help="Organization to scan")
@click.option("--repo", "-r", multiple=True, help="Specific repos to scan")
@click.option("--limit", "-n", default=3, help="Max issues to fix")
@click.option("--auto", "-a", is_flag=True, help="Auto-fix without confirmation")
@click.option("--min-score", default=50, help="Minimum fixability score")
@click.option("--model", "-m", help="AI model to use")
def contribute(org, repo, limit, auto, min_score, model):
    """One-command contribution: scan → pick → fix → PR.

    Examples:
        oss-copilot contribute --org NousResearch --limit 3
        oss-copilot contribute --repo langchain-ai/langchain --auto
    """
    client = GitHubClient()
    scanner = IssueScanner(client)
    workflow = ContributionWorkflow(client)

    if not org and not repo:
        warning("Specify --org or --repo")
        return

    # Step 1: Scan
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task("Scanning for issues...", total=None)

        try:
            if org:
                issues = scanner.scan_org(org, min_score=min_score)
            else:
                issues = scanner.scan_repos(list(repo), min_score=min_score)
            progress.update(task, completed=True)
        except Exception as e:
            progress.update(task, completed=True)
            error(f"Scan failed: {e}")
            return

    if not issues:
        warning("No tractable issues found")
        return

    # Show results
    show_issue_table(issues[:10])
    console.print()

    # Select issues
    if auto:
        selected = issues[:limit]
    else:
        console.print(f"Select issues to fix (1-{min(len(issues), 10)}, comma-separated, or 'all'):")
        choice = input("> ").strip()

        if choice.lower() == "all":
            selected = issues[:limit]
        else:
            try:
                indices = [int(x.strip()) - 1 for x in choice.split(",")]
                selected = [issues[i] for i in indices if 0 <= i < len(issues)][:limit]
            except (ValueError, IndexError):
                error("Invalid selection")
                return

    if not selected:
        warning("No issues selected")
        return

    # Step 2: Fix each
    results = []
    for i, issue in enumerate(selected, 1):
        console.print(f"\n[bold]━━━ Issue {i}/{len(selected)} ━━━[/]")
        info(f"{issue['repo']}#{issue['number']}: {issue['title']}")

        try:
            result = workflow.contribute_to_issue(
                issue["url"],
                dry_run=not auto,
                auto_push=auto,
                ai_model=model,
            )
            results.append(result)

            if result.get("success"):
                if result.get("pr_url"):
                    success(f"PR created: {result['pr_url']}")
                else:
                    success("Fix generated (dry run)")
            else:
                error(result.get("message", "Failed"))
        except Exception as e:
            error(f"Error: {e}")
            results.append({"success": False, "message": str(e)})

    # Summary
    console.print(f"\n[bold]━━━ Summary ━━━[/]")
    success_count = sum(1 for r in results if r.get("success"))
    console.print(f"  Successful: [green]{success_count}[/]/{len(results)}")
    console.print(f"  Failed: [red]{len(results) - success_count}[/]/{len(results)}")
