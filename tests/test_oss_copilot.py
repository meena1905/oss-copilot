"""Tests for oss-copilot."""

import pytest
from unittest.mock import MagicMock, patch


def test_version():
    """Test version import."""
    from oss_copilot import __version__
    assert __version__ == "0.1.0"


def test_parse_repo_url():
    """Test repo URL parsing."""
    from oss_copilot.core.github import parse_repo_url

    owner, repo = parse_repo_url("https://github.com/org/repo")
    assert owner == "org"
    assert repo == "repo"

    owner, repo = parse_repo_url("org/repo")
    assert owner == "org"
    assert repo == "repo"


def test_parse_issue_url():
    """Test issue URL parsing."""
    from oss_copilot.core.github import parse_issue_url

    owner, repo, number = parse_issue_url("https://github.com/org/repo/issues/42")
    assert owner == "org"
    assert repo == "repo"
    assert number == 42


def test_config_load_default():
    """Test loading default config."""
    from oss_copilot.utils.config import DEFAULT_CONFIG

    assert "github" in DEFAULT_CONFIG
    assert "ai" in DEFAULT_CONFIG
    assert "scanner" in DEFAULT_CONFIG
    assert "workflow" in DEFAULT_CONFIG


def test_issue_scoring():
    """Test issue fixability scoring."""
    from oss_copilot.core.scanner import IssueScanner

    scanner = IssueScanner.__new__(IssueScanner)  # Skip __init__

    # Bug with 0 comments, file reference
    issue = {
        "number": 1,
        "title": "Bug: crash on startup",
        "body": "The app crashes on line 42 of main.py\n```python\nprint(x)\n```",
        "labels": [{"name": "bug"}],
        "comments": 0,
        "created_at": "2026-04-16T00:00:00Z",
        "html_url": "https://github.com/test/test/issues/1",
    }

    scored = scanner._score_issue(issue, "test", "test")
    assert scored["fixability_score"] > 50  # High score for tractable bug


def test_ai_response_parsing():
    """Test AI response parsing."""
    from oss_copilot.utils.ai import _parse_ai_response

    # Valid JSON
    result = _parse_ai_response('{"success": true, "files": []}')
    assert result["success"] is True

    # JSON in code block
    result = _parse_ai_response('```json\n{"success": false}\n```')
    assert result["success"] is False

    # Invalid JSON
    result = _parse_ai_response("not json")
    assert result["success"] is False


@pytest.fixture
def mock_github_client():
    """Create a mock GitHub client."""
    client = MagicMock()
    client.username = "testuser"
    client.token = "test_token"
    client.get_org_repos.return_value = [
        {"name": "repo1", "open_issues_count": 5},
        {"name": "repo2", "open_issues_count": 0},
    ]
    client.get_repo_issues.return_value = [
        {
            "number": 1,
            "title": "Test issue",
            "body": "Test body",
            "labels": [{"name": "bug"}],
            "comments": 0,
            "created_at": "2026-04-16T00:00:00Z",
            "html_url": "https://github.com/org/repo1/issues/1",
        }
    ]
    return client


def test_scanner_with_mock(mock_github_client):
    """Test scanner with mocked client."""
    from oss_copilot.core.scanner import IssueScanner

    scanner = IssueScanner(client=mock_github_client)
    issues = scanner.scan_org("testorg")

    assert len(issues) > 0
    assert issues[0]["repo"] == "testorg/repo1"
    assert issues[0]["number"] == 1


def test_display_helpers():
    """Test display utility functions."""
    from oss_copilot.utils.display import success, error, warning, info
    # These should not raise
    success("test")
    error("test")
    warning("test")
    info("test")
