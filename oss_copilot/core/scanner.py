"""Issue scanner — discover and score tractable issues."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from oss_copilot.core.github import GitHubClient


# Fixability scoring weights
SCORE_WEIGHTS = {
    "zero_comments_bug": 30,
    "zero_comments_docs": 25,
    "zero_comments_other": 15,
    "has_file_reference": 25,
    "has_repro_steps": 15,
    "recent_issue": 15,  # < 7 days
    "small_scope": 10,
    "good_first_issue": 20,
    "has_labels": 5,
    "clear_title": 5,
}

# Keywords that suggest tractability
BUG_KEYWORDS = ["bug", "error", "crash", "fail", "broken", "not working", "fix"]
DOCS_KEYWORDS = ["doc", "readme", "documentation", "typo", "spelling", "grammar"]
FILE_INDICATORS = [".py", ".js", ".ts", ".go", ".rs", ".java", ".rb", "```", "line ", "file:"]


class IssueScanner:
    """Scan repos for tractable issues and score them."""

    def __init__(self, client: GitHubClient | None = None):
        self.client = client or GitHubClient()

    def scan_org(
        self,
        org: str,
        max_issues_per_repo: int = 10,
        min_score: int = 0,
    ) -> list[dict[str, Any]]:
        """Scan all repos in an organization for tractable issues."""
        repos = self.client.get_org_repos(org)
        all_issues = []

        for repo in repos:
            if repo["open_issues_count"] == 0:
                continue

            try:
                issues = self.client.get_repo_issues(
                    org, repo["name"], per_page=max_issues_per_repo
                )
                for issue in issues:
                    scored = self._score_issue(issue, org, repo["name"])
                    if scored["fixability_score"] >= min_score:
                        all_issues.append(scored)
            except Exception:
                continue

        # Sort by score descending
        all_issues.sort(key=lambda x: x["fixability_score"], reverse=True)
        return all_issues

    def scan_repos(
        self,
        repo_urls: list[str],
        max_issues_per_repo: int = 10,
        min_score: int = 0,
    ) -> list[dict[str, Any]]:
        """Scan specific repos for issues."""
        all_issues = []

        for url in repo_urls:
            owner, repo = url.rstrip("/").split("/")[-2:]
            try:
                issues = self.client.get_repo_issues(
                    owner, repo, per_page=max_issues_per_repo
                )
                for issue in issues:
                    scored = self._score_issue(issue, owner, repo)
                    if scored["fixability_score"] >= min_score:
                        all_issues.append(scored)
            except Exception:
                continue

        all_issues.sort(key=lambda x: x["fixability_score"], reverse=True)
        return all_issues

    def search(
        self,
        query: str,
        limit: int = 30,
        min_score: int = 0,
    ) -> list[dict[str, Any]]:
        """Search GitHub for issues matching query."""
        search_query = f"{query}+state:open+type:issue"
        items = self.client.search_issues(search_query, per_page=limit)

        all_issues = []
        for item in items:
            # Parse repo from URL
            repo_url = item.get("repository_url", "")
            parts = repo_url.split("/")
            if len(parts) >= 2:
                owner, repo = parts[-2], parts[-1]
                scored = self._score_issue(item, owner, repo)
                if scored["fixability_score"] >= min_score:
                    all_issues.append(scored)

        all_issues.sort(key=lambda x: x["fixability_score"], reverse=True)
        return all_issues

    def _score_issue(self, issue: dict, owner: str, repo: str) -> dict[str, Any]:
        """Score an issue by fixability (0-100)."""
        score = 0
        labels = [l.get("name", "").lower() for l in issue.get("labels", [])]
        body = (issue.get("body") or "").lower()
        title = issue.get("title", "").lower()
        comments = issue.get("comments", 0)

        # Zero comments bonus
        if comments == 0:
            if any(kw in title or kw in body for kw in BUG_KEYWORDS):
                score += SCORE_WEIGHTS["zero_comments_bug"]
            elif any(kw in title or kw in body for kw in DOCS_KEYWORDS):
                score += SCORE_WEIGHTS["zero_comments_docs"]
            else:
                score += SCORE_WEIGHTS["zero_comments_other"]

        # Has file/line reference
        if any(ind in body for ind in FILE_INDICATORS):
            score += SCORE_WEIGHTS["has_file_reference"]

        # Has reproduction steps
        repro_indicators = ["steps to reproduce", "to reproduce", "repro:", "example:", "```"]
        if any(ind in body for ind in repro_indicators):
            score += SCORE_WEIGHTS["has_repro_steps"]

        # Recent issue (< 7 days)
        created = issue.get("created_at", "")
        if created:
            try:
                created_dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
                age_days = (datetime.now(timezone.utc) - created_dt).days
                if age_days < 7:
                    score += SCORE_WEIGHTS["recent_issue"]
            except (ValueError, TypeError):
                pass

        # Good first issue label
        if "good first issue" in labels or "good-first-issue" in labels:
            score += SCORE_WEIGHTS["good_first_issue"]

        # Small scope (short body)
        if len(body) < 500:
            score += SCORE_WEIGHTS["small_scope"]

        # Has labels
        if labels:
            score += SCORE_WEIGHTS["has_labels"]

        # Clear, concise title
        if len(issue.get("title", "")) < 100:
            score += SCORE_WEIGHTS["clear_title"]

        return {
            "repo": f"{owner}/{repo}",
            "number": issue["number"],
            "title": issue["title"],
            "url": issue["html_url"],
            "labels": [l.get("name", "") for l in issue.get("labels", [])],
            "comments": comments,
            "created_at": issue.get("created_at", ""),
            "body": issue.get("body", ""),
            "fixability_score": min(score, 100),
        }
