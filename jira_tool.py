"""
JIRA ticket creation tool.

Wraps the JIRA REST API v3 'create issue' endpoint as a LangChain tool
that an agent can call.
"""

import os
import requests
from requests.auth import HTTPBasicAuth
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from typing import Optional


class JiraTicketInput(BaseModel):
    summary: str = Field(description="Short one-line title of the ticket")
    description: str = Field(description="Detailed description of the issue or task")
    issue_type: str = Field(
        default="Task",
        description="JIRA issue type, e.g. 'Task', 'Bug', 'Story'"
    )
    priority: Optional[str] = Field(
        default=None,
        description="Priority, e.g. 'High', 'Medium', 'Low'. Omit if not specified."
    )


def _get_jira_config():
    """Read JIRA connection details from environment variables."""
    base_url = os.environ["JIRA_BASE_URL"].rstrip("/")   # e.g. https://yourcompany.atlassian.net
    email = os.environ["JIRA_EMAIL"]
    api_token = os.environ["JIRA_API_TOKEN"]
    project_key = os.environ["JIRA_PROJECT_KEY"]          # e.g. "PROJ"
    return base_url, email, api_token, project_key


@tool("create_jira_ticket", args_schema=JiraTicketInput)
def create_jira_ticket(
    summary: str,
    description: str,
    issue_type: str = "Task",
    priority: Optional[str] = None,
) -> dict:
    """Create a JIRA ticket in the configured project. Returns the created
    issue key and URL, or an error message if creation failed."""

    base_url, email, api_token, project_key = _get_jira_config()

    url = f"{base_url}/rest/api/3/issue"

    fields = {
        "project": {"key": project_key},
        "summary": summary,
        "issuetype": {"name": issue_type},
        # JIRA Cloud requires description in Atlassian Document Format (ADF)
        "description": {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": description}],
                }
            ],
        },
    }

    if priority:
        fields["priority"] = {"name": priority}

    payload = {"fields": fields}

    try:
        resp = requests.post(
            url,
            json=payload,
            auth=HTTPBasicAuth(email, api_token),
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            timeout=15,
        )
    except requests.RequestException as e:
        return {"status": "error", "message": f"Network error contacting JIRA: {e}"}

    if resp.status_code == 201:
        data = resp.json()
        issue_key = data["key"]
        return {
            "status": "completed",
            "issue_key": issue_key,
            "url": f"{base_url}/browse/{issue_key}",
        }

    # JIRA returns useful error detail in the body on 400/401/403/etc.
    return {
        "status": "error",
        "message": f"JIRA API returned {resp.status_code}: {resp.text}",
    }
