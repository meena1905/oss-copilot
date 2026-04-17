"""AI-powered fix generation for issues."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from typing import Any

from oss_copilot.core.github import GitHubClient, parse_repo_url
from oss_copilot.utils.ai import generate_fix_with_ai
from oss_copilot.utils.config import get_workflow_dir


class FixGenerator:
    """Generate fixes for GitHub issues using AI analysis."""

    def __init__(self, client: GitHubClient | None = None):
        self.client = client or GitHubClient()
        self.work_dir = get_workflow_dir()

    def analyze_issue(self, owner: str, repo: str, number: int) -> dict[str, Any]:
        """Analyze an issue and prepare fix context."""
        issue = self.client.get_issue(owner, repo, number)

        # Get recent commits to check if fix already exists
        recent_commits = self.client.get_commits(owner, repo, per_page=10)
        issue_created = issue.get("created_at", "")

        for commit in recent_commits:
            commit_date = commit.get("commit", {}).get("author", {}).get("date", "")
            commit_msg = commit.get("commit", {}).get("message", "")
            if commit_date and issue_created and commit_date > issue_created:
                if f"#{number}" in commit_msg or f"fix" in commit_msg.lower():
                    return {
                        "status": "already_fixed",
                        "commit": commit,
                        "message": f"Fix already exists in commit {commit.get('sha', '')[:7]}",
                    }

        # Get default branch
        default_branch = self.client.get_default_branch(owner, repo)

        return {
            "status": "needs_fix",
            "issue": issue,
            "repo": f"{owner}/{repo}",
            "default_branch": default_branch,
        }

    def generate_fix(
        self,
        owner: str,
        repo: str,
        number: int,
        dry_run: bool = False,
        ai_model: str | None = None,
    ) -> dict[str, Any]:
        """Generate a fix for an issue, optionally as dry run."""
        analysis = self.analyze_issue(owner, repo, number)

        if analysis["status"] == "already_fixed":
            return {
                "success": False,
                "message": analysis["message"],
                "commit": analysis.get("commit"),
            }

        issue = analysis["issue"]

        if dry_run:
            return {
                "success": True,
                "dry_run": True,
                "analysis": {
                    "title": issue["title"],
                    "body": issue["body"][:500],
                    "repo": f"{owner}/{repo}",
                    "default_branch": analysis["default_branch"],
                    "labels": [l["name"] for l in issue.get("labels", [])],
                },
                "message": "Dry run — no changes made",
            }

        # Clone repo and generate fix
        repo_dir = self.work_dir / f"{owner}_{repo}_{number}"
        if not repo_dir.exists():
            self._clone_repo(owner, repo, repo_dir)

        # Read relevant files for context
        code_context = self._gather_context(repo_dir, issue)

        # Generate fix with AI
        fix_result = generate_fix_with_ai(
            issue_title=issue["title"],
            issue_body=issue["body"] or "",
            code_context=code_context,
            model=ai_model,
        )

        if fix_result.get("success"):
            # Apply fix
            self._apply_fix(repo_dir, fix_result)

            # Run lint/tests if configured
            self._run_checks(repo_dir)

            return {
                "success": True,
                "fix": fix_result,
                "repo_dir": str(repo_dir),
                "branch": f"fix/issue-{number}",
                "default_branch": analysis["default_branch"],
            }

        return {"success": False, "message": "AI could not generate a fix"}

    def _clone_repo(self, owner: str, repo: str, dest: Path):
        """Clone a fork of the repo."""
        username = self.client.username
        clone_url = f"https://{username}:${self.client.token}@github.com/{username}/{repo}.git"

        # Fork first
        try:
            self.client.fork_repo(owner, repo)
        except Exception:
            pass  # May already have fork

        import time
        time.sleep(3)  # Wait for fork to propagate

        subprocess.run(
            ["git", "clone", "--depth", "1", clone_url, str(dest)],
            check=True,
            capture_output=True,
        )

    def _gather_context(self, repo_dir: Path, issue: dict) -> str:
        """Gather relevant code context for the issue."""
        body = (issue.get("body") or "").lower()
        title = issue.get("title", "").lower()
        context_parts = []

        # Try to find mentioned files
        for path in repo_dir.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".js", ".ts", ".go", ".rs", ".md", ".txt"):
                filename = path.name.lower()
                if filename in body or filename in title:
                    try:
                        content = path.read_text()[:3000]  # Limit context
                        context_parts.append(f"=== {path.relative_to(repo_dir)} ===\n{content}")
                    except Exception:
                        pass

        # If no files found, include README and key files
        if not context_parts:
            for name in ["README.md", "README.rst", "README"]:
                readme = repo_dir / name
                if readme.exists():
                    try:
                        context_parts.append(f"=== {name} ===\n{readme.read_text()[:2000]}")
                    except Exception:
                        pass

        # Include repo structure
        try:
            tree = subprocess.run(
                ["find", str(repo_dir), "-maxdepth", "2", "-not", "-path", "*/.git/*"],
                capture_output=True, text=True, timeout=10
            )
            context_parts.append(f"=== REPO STRUCTURE ===\n{tree.stdout[:2000]}")
        except Exception:
            pass

        return "\n\n".join(context_parts[:5])  # Max 5 context sections

    def _apply_fix(self, repo_dir: Path, fix_result: dict):
        """Apply the generated fix to the repo."""
        for file_change in fix_result.get("files", []):
            file_path = repo_dir / file_change["path"]
            file_path.parent.mkdir(parents=True, exist_ok=True)

            if file_change.get("action") == "create":
                file_path.write_text(file_change["content"])
            elif file_change.get("action") == "modify":
                if file_path.exists():
                    content = file_path.read_text()
                    if file_change.get("old_string") and file_change.get("new_string"):
                        content = content.replace(
                            file_change["old_string"], file_change["new_string"]
                        )
                    else:
                        content = file_change.get("content", content)
                    file_path.write_text(content)

        # Create branch and commit
        subprocess.run(
            ["git", "checkout", "-b", fix_result.get("branch", "fix/auto-fix")],
            cwd=repo_dir, check=True, capture_output=True,
        )

        subprocess.run(
            ["git", "add", "-A"],
            cwd=repo_dir, check=True, capture_output=True,
        )

        commit_msg = fix_result.get("commit_message", "Fix: automated fix")
        subprocess.run(
            ["git", "commit", "-m", commit_msg],
            cwd=repo_dir, check=True, capture_output=True,
        )

    def _run_checks(self, repo_dir: Path):
        """Run linting and tests if available."""
        # Try ruff
        if (repo_dir / "pyproject.toml").exists() or (repo_dir / "setup.py").exists():
            subprocess.run(
                ["ruff", "check", "--fix", "."],
                cwd=repo_dir, capture_output=True, timeout=60,
            )

        # Try pytest (just discovery, not full run)
        if (repo_dir / "tests").exists() or (repo_dir / "test").exists():
            subprocess.run(
                ["python", "-m", "pytest", "--collect-only", "-q"],
                cwd=repo_dir, capture_output=True, timeout=30,
            )
