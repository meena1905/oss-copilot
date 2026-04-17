"""Configuration management for oss-copilot."""

import os
from pathlib import Path
from typing import Any

import yaml

CONFIG_DIR = Path.home() / ".oss-copilot"
CONFIG_FILE = CONFIG_DIR / "config.yaml"
CREDENTIALS_FILE = CONFIG_DIR / ".credentials"

DEFAULT_CONFIG = {
    "github": {
        "token": "",
        "username": "",
    },
    "ai": {
        "provider": "openai",
        "model": "gpt-4o-mini",
        "api_key": "",
        "base_url": "",
    },
    "scanner": {
        "default_org": "",
        "max_issues_per_repo": 10,
        "min_fixability_score": 40,
        "exclude_labels": ["wontfix", "duplicate", "invalid"],
    },
    "workflow": {
        "work_dir": "/tmp/oss-copilot-work",
        "auto_lint": True,
        "auto_test": True,
        "commit_style": "conventional",
        "clone_depth": 1,
    },
    "display": {
        "color": True,
        "spinner": True,
        "compact": False,
    },
}


def ensure_config_dir():
    """Create config directory if it doesn't exist."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def load_config() -> dict[str, Any]:
    """Load configuration from file."""
    if not CONFIG_FILE.exists():
        return DEFAULT_CONFIG.copy()

    with open(CONFIG_FILE) as f:
        user_config = yaml.safe_load(f) or {}

    # Merge with defaults
    config = DEFAULT_CONFIG.copy()
    for section, values in user_config.items():
        if section in config and isinstance(values, dict):
            config[section].update(values)
        else:
            config[section] = values

    return config


def save_config(config: dict[str, Any]):
    """Save configuration to file."""
    ensure_config_dir()
    with open(CONFIG_FILE, "w") as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)


def get_github_token() -> str:
    """Get GitHub token from config or environment."""
    # Check environment first
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token

    # Check git credentials
    cred_file = Path.home() / ".git-credentials"
    if cred_file.exists():
        content = cred_file.read_text().strip()
        if "ghp_" in content:
            return content.split("ghp_")[1].split("@")[0].split(":")[0]
            # Handle format: https://user:ghp_xxx@github.com

    # Check oss-copilot config
    config = load_config()
    return config.get("github", {}).get("token", "")


def get_github_username() -> str:
    """Get GitHub username from config."""
    config = load_config()
    return config.get("github", {}).get("username", "")


def get_ai_config() -> dict[str, str]:
    """Get AI provider configuration."""
    config = load_config()
    ai = config.get("ai", {})
    # Also check environment
    if not ai.get("api_key"):
        ai["api_key"] = (
            os.environ.get("OPENAI_API_KEY", "")
            if ai.get("provider") == "openai"
            else os.environ.get("ANTHROPIC_API_KEY", "")
        )
    return ai


def get_workflow_dir() -> Path:
    """Get the working directory for clone/fix operations."""
    config = load_config()
    work_dir = Path(config.get("workflow", {}).get("work_dir", "/tmp/oss-copilot-work"))
    work_dir.mkdir(parents=True, exist_ok=True)
    return work_dir
