"""Init command - setup oss-copilot configuration."""

import click
from rich.console import Console
from rich.prompt import Prompt

from oss_copilot.utils.config import (
    CONFIG_FILE,
    load_config,
    save_config,
)

console = Console()


@click.command("init")
@click.option("--github-token", "-t", help="GitHub personal access token")
@click.option("--github-username", "-u", help="GitHub username")
@click.option("--ai-provider", type=click.Choice(["openai", "anthropic", "local"]), default="openai")
@click.option("--ai-key", help="AI API key")
def init_config(github_token, github_username, ai_provider, ai_key):
    """Initialize oss-copilot configuration."""
    console.print("\n[bold cyan]🚀 oss-copilot Configuration[/]\n")

    config = load_config()

    # GitHub
    console.print("[bold]GitHub Configuration[/]")
    if not github_token:
        github_token = Prompt.ask("GitHub token", password=True, default="")
    if not github_username:
        github_username = Prompt.ask(
            "GitHub username",
            default=config.get("github", {}).get("username", ""),
        )

    config["github"]["token"] = github_token
    config["github"]["username"] = github_username

    # AI
    console.print("\n[bold]AI Configuration[/]")
    config["ai"]["provider"] = ai_provider
    if not ai_key:
        ai_key = Prompt.ask(
            f"{ai_provider.title()} API key",
            password=True,
            default="",
        )
    config["ai"]["api_key"] = ai_key

    if ai_provider == "local":
        base_url = Prompt.ask(
            "Local API base URL",
            default="http://localhost:8000/v1",
        )
        config["ai"]["base_url"] = base_url

    # Scanner defaults
    console.print("\n[bold]Scanner Defaults[/]")
    default_org = Prompt.ask(
        "Default organization to scan",
        default=config.get("scanner", {}).get("default_org", ""),
    )
    config["scanner"]["default_org"] = default_org

    # Save
    save_config(config)
    console.print(f"\n[green]✓ Config saved to {CONFIG_FILE}[/]")
    console.print("\nTry: [cyan]oss-copilot scan --org NousResearch[/]")
