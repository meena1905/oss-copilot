"""GitHub API wrapper for oss-copilot."""

from __future__ import annotations

import time
from typing import Any

import httpx

from oss_copilot.utils.config import get_github_token, get_github_username

API_BASE = "https://api.github.com"
DEFAULT_HEADERS = {
    "Accept": "application/vnd.github.v3+json",
    "X-GitHub-Api-Version": "2022-11-28",
}


class GitHubClient:
    """GitHub REST API client with rate limiting and error handling."""

    def __init__(self, token: str | None = None):
        self.token = token or get_github_token()
        self.username = get_github_username()
        self._client: httpx.Client | None = None

    @property
    def client(self) -> httpx.Client:
        if self._client is None:
            headers = {**DEFAULT_HEADERS}
            if self.token:
                headers["Authorization"] = f"token {self.token}"
            self._client = httpx.Client(
                headers=headers,
                timeout=30.0,
                follow_redirects=True,
            )
        return self._client

    def close(self):
        if self._client:
            self._client.close()
            self._client = None

    def _request(self, method: str, path: str, **kwargs) -> httpx.Response:
        """Make API request with rate limit handling."""
        url = f"{API_BASE}{path}" if path.startswith("/") else path

        for attempt in range(3):
            resp = self.client.request(method, url, **kwargs)

            # Handle rate limiting
            if resp.status_code == 403 and "rate limit" in resp.text.lower():
                reset_time = int(resp.headers.get("X-RateLimit-Reset", 0))
                wait = max(reset_time - time.time(), 60)
                time.sleep(min(wait, 300))
                continue

            if resp.status_code == 404:
                return resp  # Let caller handle 404

            resp.raise_for_status()
            return resp

        raise Exception("Rate limit exceeded after retries")

    def get(self, path: str, params: dict | None = None) -> dict | list:
        resp = self._request("GET", path, params=params)
        return resp.json()

    def post(self, path: str, data: dict) -> dict:
        resp = self._request("POST", path, json=data)
        return resp.json()

    def get_user(self) -> dict:
        """Get authenticated user info."""
        return self.get("/user")

    def get_org_repos(self, org: str, per_page: int = 100) -> list[dict]:
        """List repos in an organization."""
        return self.get(f"/orgs/{org}/repos", params={
            "per_page": per_page,
            "sort": "updated",
            "type": "public",
        })

    def get_repo_issues(
        self,
        owner: str,
        repo: str,
        state: str = "open",
        sort: str = "created",
        direction: str = "desc",
        per_page: int = 15,
    ) -> list[dict]:
        """Get issues for a repo (excluding PRs)."""
        all_items = self.get(f"/repos/{owner}/{repo}/issues", params={
            "state": state,
            "sort": sort,
            "direction": direction,
            "per_page": per_page,
        })
        # Filter out PRs (they appear as issues in the API)
        return [i for i in all_items if "pull_request" not in i]

    def get_issue(self, owner: str, repo: str, number: int) -> dict:
        """Get a single issue with full body."""
        return self.get(f"/repos/{owner}/{repo}/issues/{number}")

    def get_repo(self, owner: str, repo: str) -> dict:
        """Get repo metadata."""
        return self.get(f"/repos/{owner}/{repo}")

    def get_commits(self, owner: str, repo: str, per_page: int = 5) -> list[dict]:
        """Get recent commits."""
        return self.get(f"/repos/{owner}/{repo}/commits", params={"per_page": per_page})

    def fork_repo(self, owner: str, repo: str) -> dict:
        """Fork a repository."""
        return self.post(f"/repos/{owner}/{repo}/forks", data={})

    def create_pull(
        self,
        owner: str,
        repo: str,
        title: str,
        body: str,
        head: str,
        base: str = "main",
    ) -> dict:
        """Create a pull request (cross-fork)."""
        # head must include username for cross-fork: "username:branch"
        if ":" not in head:
            head = f"{self.username}:{head}"
        return self.post(f"/repos/{owner}/{repo}/pulls", data={
            "title": title,
            "body": body,
            "head": head,
            "base": base,
        })

    def comment_on_issue(self, owner: str, repo: str, number: int, body: str) -> dict:
        """Add comment to an issue."""
        return self.post(f"/repos/{owner}/{repo}/issues/{number}/comments", data={"body": body})

    def search_issues(self, query: str, per_page: int = 30) -> list[dict]:
        """Search issues across GitHub."""
        result = self.get("/search/issues", params={
            "q": query,
            "per_page": per_page,
            "sort": "created",
            "order": "desc",
        })
        return result.get("items", [])

    def get_user_prs(self, state: str = "all") -> list[dict]:
        """Get PRs authored by the authenticated user."""
        result = self.get("/search/issues", params={
            "q": f"is:pr+author:{self.username}+state:{state}",
            "per_page": 100,
            "sort": "updated",
            "order": "desc",
        })
        return result.get("items", [])

    def get_default_branch(self, owner: str, repo: str) -> str:
        """Get default branch name."""
        data = self.get_repo(owner, repo)
        return data.get("default_branch", "main")


def parse_repo_url(url: str) -> tuple[str, str]:
    """Parse owner/repo from GitHub URL or shorthand."""
    url = url.rstrip("/")
    if "github.com" in url:
        parts = url.split("github.com/")[-1].split("/")
        return parts[0], parts[1]
    if "/" in url:
        parts = url.split("/")
        return parts[-2], parts[-1]
    raise ValueError(f"Cannot parse repo from: {url}")


def parse_issue_url(url: str) -> tuple[str, str, int]:
    """Parse owner/repo/number from GitHub issue URL."""
    if "github.com" in url and "/issues/" in url:
        parts = url.rstrip("/").split("/")
        owner = parts[-3]
        repo = parts[-2]
        number = int(parts[-1])
        return owner, repo, number
    raise ValueError(f"Cannot parse issue URL from: {url}")
