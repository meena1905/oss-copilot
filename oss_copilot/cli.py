"""Main CLI entry point for oss-copilot."""

import click
from rich.console import Console
from rich.panel import Panel

from oss_copilot import __version__
from oss_copilot.commands.contribute import contribute
from oss_copilot.commands.dashboard import dashboard
from oss_copilot.commands.fix import fix
from oss_copilot.commands.init import init_config
from oss_copilot.commands.scan import scan
from oss_copilot.commands.stats import stats

console = Console()


BANNER = r"""
  ___  ___ ___  ____   ___                _ _       
 / _ \/ __/ __|/ ___| / _ \ _ __ ___  __| (_) ___  
| (_) \__ \__ \\___ \| | | | '__/ _ \/ _` | |/ _ \ 
 \__,_|___/___/____) | |_| | | |  __/ (_| | | (_) |
                  |_/ \___/|_|  \___|\__,_|_|\___/ 
                                               v[version]
"""


@click.group()
@click.version_option(version=__version__, prog_name="oss-copilot")
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
@click.pass_context
def cli(ctx, verbose):
    """oss-copilot: AI-powered open source contribution toolkit.

    Find issues worth fixing, generate intelligent fixes,
    and create PRs — all from your terminal.
    """
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose

    if ctx.invoked_subcommand is None:
        console.print(Panel(BANNER.replace("[version]", __version__), border_style="cyan"))
        console.print("Use [bold cyan]oss-copilot --help[/] to get started.")


# Register commands
cli.add_command(init_config)
cli.add_command(scan)
cli.add_command(fix)
cli.add_command(contribute)
cli.add_command(stats)
cli.add_command(dashboard)


def main():
    cli()


if __name__ == "__main__":
    main()
