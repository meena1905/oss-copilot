"""Contribution tracking and statistics."""

from __future__ import annotations

import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

from oss_copilot.core.github import GitHubClient
from oss_copilot.utils.config import CONFIG_DIR


STATS_FILE = CONFIG_DIR / "contribution_stats.json"
PR_LOG_FILE = CONFIG_DIR / "pr_log.json"


class ContributionTracker:
    """Track and analyze open source contributions."""

    def __init__(self, client: GitHubClient | None = None):
        self.client = client or GitHubClient()

    def get_stats(self) -> dict[str, Any]:
        """Get comprehensive contribution statistics."""
        prs = self.client.get_user_prs(state="all")

        now = datetime.now(timezone.utc)
        week_ago = now - timedelta(days=7)
        month_ago = now - timedelta(days=30)

        open_prs = [p for p in prs if p.get("state") == "open"]
        closed_prs = [p for p in prs if p.get("state") == "closed"]
        merged_prs = [p for p in closed_prs if p.get("pull_request", {}).get("merged_at")]

        this_week = [p for p in prs if self._parse_date(p.get("updated_at", "")) > week_ago]
        this_month = [p for p in prs if self._parse_date(p.get("updated_at", "")) > month_ago]

        # Count unique repos
        repos = set()
        for pr in prs:
            repo_url = pr.get("repository_url", "")
            if repo_url:
                repos.add(repo_url.split("/")[-1])

        # Calculate streak
        streak = self._calculate_streak(prs)

        return {
            "total": len(prs),
            "open_prs": len(open_prs),
            "closed_prs": len(closed_prs),
            "merged_prs": len(merged_prs),
            "issues_fixed": len(merged_prs),
            "repos": len(repos),
            "streak": streak,
            "this_week": len(this_week),
            "this_month": len(this_month),
        }

    def get_pr_details(self, limit: int = 20) -> list[dict[str, Any]]:
        """Get detailed PR information."""
        prs = self.client.get_user_prs(state="all")
        details = []

        for pr in prs[:limit]:
            is_merged = bool(pr.get("pull_request", {}).get("merged_at"))
            details.append({
                "title": pr.get("title", ""),
                "repo": pr.get("repository_url", "").split("/")[-1] or "unknown",
                "state": pr.get("state", "open"),
                "merged": is_merged,
                "url": pr.get("html_url", ""),
                "created_at": pr.get("created_at", ""),
                "updated_at": pr.get("updated_at", ""),
                "comments": pr.get("comments", 0),
            })

        return details

    def export_report(self, output_path: str | Path | None = None) -> str:
        """Export contribution report as markdown."""
        stats = self.get_stats()
        prs = self.get_pr_details(limit=30)

        username = self.client.username or "developer"
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        report = f"""# Open Source Contribution Report

**User:** {username}
**Generated:** {now}

## Summary

| Metric | Value |
|--------|-------|
| Total PRs | {stats['total']} |
| Open PRs | {stats['open_prs']} |
| Merged PRs | {stats['merged_prs']} |
| Issues Fixed | {stats['issues_fixed']} |
| Repos Contributed | {stats['repos']} |
| Current Streak | {stats['streak']} days |
| This Week | {stats['this_week']} |
| This Month | {stats['this_month']} |

## Recent Pull Requests

| Status | Repository | Title | Created |
|--------|-----------|-------|---------|
"""
        for pr in prs[:15]:
            status = "Merged" if pr["merged"] else pr["state"].capitalize()
            report += f"| {status} | {pr['repo']} | {pr['title'][:50]} | {pr['created_at'][:10]} |\n"

        if output_path:
            Path(output_path).write_text(report)

        return report

    def _parse_date(self, date_str: str) -> datetime:
        """Parse ISO date string."""
        if not date_str:
            return datetime.min.replace(tzinfo=timezone.utc)
        try:
            return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        except (ValueError, TypeError):
            return datetime.min.replace(tzinfo=timezone.utc)

    def _calculate_streak(self, prs: list[dict]) -> int:
        """Calculate current contribution streak in days."""
        if not prs:
            return 0

        now = datetime.now(timezone.utc)
        dates = set()

        for pr in prs:
            dt = self._parse_date(pr.get("updated_at", ""))
            dates.add(dt.date())

        # Check consecutive days from today
        streak = 0
        current = now.date()

        while current in dates:
            streak += 1
            current -= timedelta(days=1)

        return streak
