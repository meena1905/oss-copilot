"""Fix command — generate and apply fixes for issues."""

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Confirm

from oss_copilot.core.github import GitHubClient, parse_issue_url
from oss_copilot.core.fixer import FixGenerator
from oss_copilot.utils.display import success, error, info, warning

console = Console()


@click.command("fix")
@click.argument("issue_url")
@click.option("--dry-run", "-n", is_flag=True, help="Analyze only, don't create fix")
@click.option("--auto-push", "-p", is_flag=True, help="Auto-push and create PR")
@click.option("--model", "-m", help="AI model to use for fix generation")
def fix(issue_url, dry_run, auto_push, model):
    """Generate a fix for a GitHub issue.

    ISSUE_URL: Full GitHub issue URL (e.g., https://github.com/org/repo/issues/42)

    Examples:
        oss-copilot fix https://github.com/org/repo/issues/42
        oss-copilot fix --dry-run https://github.com/org/repo/issues/42
        oss-copilot fix --auto-push https://github.com/org/repo/issues/42
    """
    try:
        owner, repo, number = parse_issue_url(issue_url)
    except ValueError:
        error(f"Invalid issue URL: {issue_url}")
        console.print("Expected format: https://github.com/owner/repo/issues/NUMBER")
        return

    client = GitHubClient()
    fixer = FixGenerator(client)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        # Step 1: Analyze
        task = progress.add_task(f"Analyzing {owner}/{repo}#{number}...", total=None)

        try:
            analysis = fixer.analyze_issue(owner, repo, number)
            progress.update(task, completed=True)

            if analysis["status"] == "already_fixed":
                warning(analysis["message"])
                return

            issue = analysis["issue"]
            info(f"Issue: {issue['title']}")

            if dry_run:
                console.print(f"\n  Repository: {owner}/{repo}")
                console.print(f"  Default branch: {analysis['default_branch']}")
                console.print(f"  Labels: {[l['name'] for l in issue.get('labels', [])]}")
                console.print(f"  Body preview: {(issue.get('body') or '')[:200]}...")
                console.print("\n[yellow]Dry run — no changes made[/]")
                return

            # Step 2: Generate fix
            task2 = progress.add_task("Generating fix with AI...", total=None)
            fix_result = fixer.generate_fix(owner, repo, number, dry_run=False, ai_model=model)
            progress.update(task2, completed=True)

            if fix_result.get("success"):
                success(f"Fix generated: {fix_result.get('repo_dir', '')}")
                info(f"Branch: {fix_result.get('branch', '')}")

                if auto_push:
                    from oss_copilot.core.workflow import ContributionWorkflow
                    workflow = ContributionWorkflow(client)

                    task3 = progress.add_task("Pushing and creating PR...", total=None)
                    result = workflow.contribute_to_issue(issue_url, auto_push=True, ai_model=model)
                    progress.update(task3, completed=True)

                    if result.get("success") and result.get("pr_url"):
                        success(f"PR created: {result['pr_url']}")
                    else:
                        error(f"Failed: {result.get('message', 'Unknown error')}")
                else:
                    console.print("\nTo push and create PR, run with --auto-push")
            else:
                error(fix_result.get("message", "Fix generation failed"))

        except Exception as e:
            progress.update(task, completed=True)
            error(f"Error: {e}")
