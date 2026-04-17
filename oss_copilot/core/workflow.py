"""Contribution workflow automation."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from oss_copilot.core.github import GitHubClient, parse_issue_url
from oss_copilot.core.fixer import FixGenerator
from oss_copilot.utils.config import get_workflow_dir, load_config


class ContributionWorkflow:
    """Automate the fork → clone → branch → fix → commit → PR workflow."""

    def __init__(self, client: GitHubClient | None = None):
        self.client = client or GitHubClient()
        self.fixer = FixGenerator(client)
        self.work_dir = get_workflow_dir()

    def contribute_to_issue(
        self,
        issue_url: str,
        dry_run: bool = False,
        auto_push: bool = True,
        ai_model: str | None = None,
    ) -> dict[str, Any]:
        """Full contribution workflow for a single issue."""
        owner, repo, number = parse_issue_url(issue_url)

        result = {
            "issue_url": issue_url,
            "repo": f"{owner}/{repo}",
            "number": number,
            "steps": [],
        }

        # Step 1: Analyze
        analysis = self.fixer.analyze_issue(owner, repo, number)
        result["steps"].append({"step": "analyze", "status": analysis["status"]})

        if analysis["status"] == "already_fixed":
            result["success"] = False
            result["message"] = analysis["message"]
            return result

        # Step 2: Generate fix
        fix_result = self.fixer.generate_fix(
            owner, repo, number,
            dry_run=dry_run,
            ai_model=ai_model,
        )
        result["steps"].append({
            "step": "fix",
            "status": "success" if fix_result["success"] else "failed",
        })

        if not fix_result["success"]:
            result["success"] = False
            result["message"] = fix_result.get("message", "Fix generation failed")
            return result

        if dry_run:
            result["success"] = True
            result["dry_run"] = True
            result["analysis"] = fix_result.get("analysis")
            return result

        # Step 3: Push to fork
        if auto_push:
            repo_dir = Path(fix_result["repo_dir"])
            branch = fix_result["branch"]
            push_result = self._push_branch(repo_dir, branch)
            result["steps"].append({"step": "push", "status": push_result["status"]})

            if push_result["status"] == "success":
                # Step 4: Create PR
                pr_result = self._create_pr(owner, repo, number, branch, analysis["issue"])
                result["steps"].append({"step": "pr", "status": "success", "pr": pr_result})
                result["success"] = True
                result["pr_url"] = pr_result.get("html_url")
            else:
                result["success"] = False
                result["message"] = push_result.get("message", "Push failed")

        return result

    def batch_contribute(
        self,
        issues: list[dict],
        limit: int = 3,
        auto: bool = False,
        ai_model: str | None = None,
    ) -> list[dict[str, Any]]:
        """Contribute to multiple issues in batch."""
        results = []
        count = 0

        for issue in issues[:limit]:
            if count >= limit:
                break

            url = issue.get("url")
            if not url:
                continue

            try:
                result = self.contribute_to_issue(
                    url,
                    dry_run=not auto,
                    auto_push=auto,
                    ai_model=ai_model,
                )
                results.append(result)
                count += 1
            except Exception as e:
                results.append({
                    "issue_url": url,
                    "success": False,
                    "message": str(e),
                })

        return results

    def _push_branch(self, repo_dir: Path, branch: str) -> dict[str, Any]:
        """Push branch to fork."""
        username = self.client.username
        token = self.client.token

        try:
            # Set remote with token
            subprocess.run(
                ["git", "remote", "set-url", "origin",
                 f"https://{username}:{token}@github.com/{username}/{repo_dir.name}.git"],
                cwd=repo_dir, check=True, capture_output=True,
            )

            # Push
            result = subprocess.run(
                ["git", "push", "-u", "origin", branch],
                cwd=repo_dir, capture_output=True, text=True,
            )

            if result.returncode == 0:
                return {"status": "success"}
            else:
                return {"status": "failed", "message": result.stderr}
        except Exception as e:
            return {"status": "failed", "message": str(e)}

    def _create_pr(
        self,
        owner: str,
        repo: str,
        number: int,
        branch: str,
        issue: dict,
    ) -> dict:
        """Create PR linking to the issue."""
        title = f"fix #{number}: {issue['title'][:60]}"
        body = (
            f"Fixes #{number}\n\n"
            f"## Changes\n"
            f"Automated fix for: {issue['title']}\n\n"
            f"---\n"
            f"*Generated by [oss-copilot](https://github.com/vominh1919/oss-copilot)*"
        )

        default_branch = self.client.get_default_branch(owner, repo)

        pr = self.client.create_pull(
            owner, repo,
            title=title,
            body=body,
            head=branch,
            base=default_branch,
        )

        # Comment on original issue
        try:
            self.client.comment_on_issue(
                owner, repo, number,
                f"I've created a fix for this issue: {pr.get('html_url', '')}",
            )
        except Exception:
            pass  # Non-critical

        return pr
