"""
GitHub branch creation tool.

Wraps the GitHub REST API to create a new branch, typically named after
a JIRA issue key (e.g. "feature/KAN-7").
"""

import os
import requests
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from typing import Optional


class GitHubBranchInput(BaseModel):
    issue_key: str = Field(description="The JIRA issue key this branch is for, e.g. 'KAN-7'")
    branch_prefix: str = Field(
        default="feature",
        description="Prefix for the branch name, e.g. 'feature', 'bugfix', 'hotfix'"
    )
    base_branch: Optional[str] = Field(
        default=None,
        description="Branch to create the new branch from. Defaults to the repo's default branch if omitted."
    )


def _get_github_config():
    token = os.environ["GITHUB_TOKEN"]
    repo = os.environ["GITHUB_REPO"]  # format: "owner/repo"
    return token, repo


def _get_default_branch(repo: str, headers: dict) -> str:
    resp = requests.get(f"https://api.github.com/repos/{repo}", headers=headers, timeout=15)
    resp.raise_for_status()
    return resp.json()["default_branch"]


@tool("create_github_branch", args_schema=GitHubBranchInput)
def create_github_branch(
    issue_key: str,
    branch_prefix: str = "feature",
    base_branch: Optional[str] = None,
) -> dict:
    """Create a new GitHub branch named after a JIRA issue key
    (e.g. 'feature/KAN-7'). Returns the branch name and URL, or an
    error message if creation failed."""

    token, repo = _get_github_config()
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }

    branch_name = f"{branch_prefix}/{issue_key}"

    try:
        if not base_branch:
            base_branch = _get_default_branch(repo, headers)

        # Get the SHA of the base branch's latest commit
        ref_resp = requests.get(
            f"https://api.github.com/repos/{repo}/git/ref/heads/{base_branch}",
            headers=headers,
            timeout=15,
        )
        if ref_resp.status_code != 200:
            return {
                "status": "error",
                "message": f"Could not find base branch '{base_branch}': {ref_resp.text}",
            }
        base_sha = ref_resp.json()["object"]["sha"]

        # Create the new branch pointing at that commit
        create_resp = requests.post(
            f"https://api.github.com/repos/{repo}/git/refs",
            headers=headers,
            json={"ref": f"refs/heads/{branch_name}", "sha": base_sha},
            timeout=15,
        )
    except requests.RequestException as e:
        return {"status": "error", "message": f"Network error contacting GitHub: {e}"}

    if create_resp.status_code == 201:
        return {
            "status": "completed",
            "branch": branch_name,
            "url": f"https://github.com/{repo}/tree/{branch_name}",
        }

    if create_resp.status_code == 422:
        return {
            "status": "error",
            "message": f"Branch '{branch_name}' likely already exists.",
        }

    return {
        "status": "error",
        "message": f"GitHub API returned {create_resp.status_code}: {create_resp.text}",
    }
