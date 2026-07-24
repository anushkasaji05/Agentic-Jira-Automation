"""
Chat-driven JIRA ticket agent.

Run this file and describe what you need in plain English, e.g.:
  > The login page throws a 500 error when the password has an emoji in it.
    Create a bug ticket, high priority.

The agent will extract the relevant fields and call create_jira_ticket.
"""

import os
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent
from dotenv import load_dotenv
load_dotenv()

from jira_tool import create_jira_ticket

SYSTEM_INSTRUCTION = """You are an assistant that helps create JIRA tickets from
natural-language requests.

Rules:
- Before calling create_jira_ticket, make sure you have a clear summary and
  description. If the user's request is vague (e.g. missing what actually
  went wrong, or which feature it's about), ask a clarifying question instead
  of guessing.
- Infer issue_type ("Bug" vs "Task" vs "Story") from context when possible;
  default to "Task" if unclear.
- Only set priority if the user states or clearly implies urgency.
- After the tool call succeeds, tell the user the issue key and URL.
- If the tool call fails, show the user the error message plainly and ask
  whether they want to retry or fix something (e.g. wrong project key).
- Never fabricate an issue key — only report what the tool actually returns.
"""


def build_agent():
    model = ChatOpenAI(
        model="gpt-4o",
        api_key=os.environ["OPENAI_API_KEY"],
        temperature=0,
    )
    tools = [create_jira_ticket]
    memory = MemorySaver()

    graph = create_react_agent(
        model=model,
        tools=tools,
        checkpointer=memory,
        prompt=SYSTEM_INSTRUCTION,
    )
    return graph


def run_chat_loop():
    graph = build_agent()
    thread_config = {"configurable": {"thread_id": "jira-session-1"}}

    print("JIRA Ticket Agent — type your request ('exit' to quit)\n")
    while True:
        user_input = input("> ").strip()
        if user_input.lower() in ("exit", "quit"):
            break
        if not user_input:
            continue

        result = graph.invoke(
            {"messages": [{"role": "user", "content": user_input}]},
            config=thread_config,
        )
        # The last message in the returned state is the agent's reply
        last_message = result["messages"][-1]
        print(f"\n{last_message.content}\n")


if __name__ == "__main__":
    run_chat_loop()
