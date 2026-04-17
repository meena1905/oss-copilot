"""Entry point for oss-copilot CLI."""

import sys


def main():
    from oss_copilot.cli import cli

    sys.exit(cli())


if __name__ == "__main__":
    main()
