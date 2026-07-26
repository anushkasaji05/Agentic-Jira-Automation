# JIRA + GitHub A2A Agent System

Two independent agents — a **JIRA Agent** and a **GitHub Agent** — that
communicate using Google's A2A (Agent-to-Agent) protocol structure. The
JIRA Agent creates tickets from natural-language requests, then hands off
the created issue_key to the GitHub Agent via a structured A2A `Message`,
which creates a matching branch.

This mirrors the original article's design: standardized `Message`/`Part`
types (`common/types.py`), each agent built independently with its own
model, tools, and memory, and communication happening through `DataPart`
(machine-readable) and `TextPart` (human-readable) content rather than
shared state or direct function calls.

## Architecture

```
common/types.py    — A2A type system: Message, TextPart, DataPart, Task, Artifact
jira_tool.py        — create_jira_ticket (JIRA REST API v3)
github_tool.py       — create_github_branch (GitHub REST API)
jira_agent.py        — JiraAgent: LangGraph agent + prepare_message_for_github_agent()
github_agent.py       — GitHubAgent: LangGraph agent + handle_message()
main.py              — orchestrator: chat loop wiring the two agents together
agent.py              — (legacy) single-agent version with both tools combined
```

## How a request flows

1. You type a request into `main.py`'s chat loop.
2. `JiraAgent.handle_user_message()` runs its own ReAct loop, calls
   `create_jira_ticket` if it has enough detail, and returns the created
   `issue_key`.
3. `JiraAgent.prepare_message_for_github_agent()` packages that `issue_key`
   into an A2A `Message`, with a human-readable `TextPart` and a structured
   `DataPart`.
4. `GitHubAgent.handle_message()` receives that `Message`, extracts the
   `issue_key` from its `DataPart`, and runs its own ReAct loop to call
   `create_github_branch`.
5. Both agents' replies are printed.

## Setup

1. Create a JIRA API token: https://id.atlassian.com/manage-profile/security/api-tokens
   (use the plain "Create API token" button, not the scoped variant, unless
   you know exactly which scopes you need)
2. Create a GitHub Personal Access Token (classic, `repo` scope):
   https://github.com/settings/tokens
3. Create a GitHub repo to hold your project code, with at least one commit.
4. Copy `.env.example` to `.env` and fill in your values:
   ```
   cp .env.example .env
   ```
5. Install dependencies:
   ```
   pip install -r requirements.txt
   pip install langchain-openai python-dotenv
   ```

## Run

```
python3 main.py
```

Then type a request like:

```
> Users can't reset their password when their email has a plus sign in it.
  Create a bug ticket, high priority.
```

You'll see the JIRA Agent's reply (with the created issue key), followed by
the GitHub Agent's reply (with the created branch name, e.g. `bugfix/KAN-9`).

## Files

- `common/types.py` — A2A type system
- `jira_tool.py` / `github_tool.py` — the actual API-calling tools
- `jira_agent.py` / `github_agent.py` — the two independent agents
- `main.py` — orchestrator / entry point (**use this**, not `agent.py`)
- `agent.py` — legacy single-agent combined version, kept for reference
- `requirements.txt`, `.env.example` — dependencies and config template

## Next steps

- Swap the chat-loop trigger for a webhook (Slack, CI/CD failure hook)
- Add a third agent (e.g. an Auto-Label agent) that both agents can hand
  off to, to see the pattern scale beyond two agents
- Add a confirmation step before either tool call fires, for a human-in-the-loop check
- If you want the *fully* faithful A2A setup (each agent as its own HTTP
  server with an Agent Card for discovery, per Google's actual A2A spec),
  that's a bigger step up in infrastructure — happy to help with that next
  if your project calls for it
