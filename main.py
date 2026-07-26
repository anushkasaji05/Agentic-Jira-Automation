"""
main.py

Orchestrates the two-agent A2A system:
  1. You type a request.
  2. The JIRA Agent creates a ticket.
  3. If successful, the JIRA Agent packages the issue_key into an A2A
     Message and hands it off to the GitHub Agent.
  4. The GitHub Agent creates a matching branch and returns a result Message.

This mirrors the article's architecture: two independent agents, each with
their own model/tools/memory, communicating via structured A2A Messages
rather than shared state.
"""

from dotenv import load_dotenv

load_dotenv()

from jira_agent import JiraAgent
from github_agent import GitHubAgent


def run_chat_loop():
    jira_agent = JiraAgent()
    github_agent = GitHubAgent()

    print("A2A JIRA + GitHub Agent — type your request ('exit' to quit)\n")

    while True:
        user_input = input("> ").strip()
        if user_input.lower() in ("exit", "quit"):
            break
        if not user_input:
            continue

        # Step 1: JIRA Agent handles the request
        jira_result = jira_agent.handle_user_message(user_input)
        print(f"\n[JIRA Agent] {jira_result['reply']}\n")

        # Step 2: if a ticket was created, hand off to the GitHub Agent
        issue_key = jira_result["issue_key"]
        if issue_key:
            handoff_message = jira_agent.prepare_message_for_github_agent(issue_key)
            github_response = github_agent.handle_message(handoff_message)
            reply_text = next(
                (p.text for p in github_response.parts if p.type == "text"),
                "(no response text)",
            )
            print(f"[GitHub Agent] {reply_text}\n")
        else:
            # No ticket created this turn (e.g. agent asked a clarifying
            # question instead) — nothing to hand off yet.
            pass


if __name__ == "__main__":
    run_chat_loop()
