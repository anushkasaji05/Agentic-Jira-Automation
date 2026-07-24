# JIRA Ticket Agent

A chat-based agent that creates JIRA tickets from natural-language requests,
built with LangGraph + Claude.

## Setup

1. Create a JIRA API token: https://id.atlassian.com/manage-profile/security/api-tokens
2. Copy `.env.example` to `.env` and fill in your values:
   ```
   cp .env.example .env
   ```
3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
4. Load your `.env` file (e.g. with `python-dotenv`, or export the vars manually):
   ```
   export $(cat .env | xargs)
   ```

## Run

```
python agent.py
```

Then type requests like:

```
> The checkout page crashes when a user applies two discount codes at once.
  Create a bug ticket, high priority.
```

The agent will ask clarifying questions if your request is missing key
details, then create the ticket and report back the issue key and URL.

## Files

- `jira_tool.py` — the `create_jira_ticket` tool (direct JIRA REST API v3 call)
- `agent.py` — LangGraph ReAct agent + chat loop
- `requirements.txt` — dependencies
- `.env.example` — required environment variables

## Next steps (from here you can extend toward the article's full setup)

- Swap the chat loop for a webhook trigger (Slack slash command, CI/CD failure hook)
- Add a second agent/tool for GitHub branch creation, keyed off the returned `issue_key`
- Add a confirmation step before the tool call fires, if you want a human-in-the-loop check
- Persist `thread_id` per user/channel instead of hardcoding it, so conversations don't collide
