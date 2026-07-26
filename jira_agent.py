"""
jira_agent.py

The JIRA Agent: a LangGraph ReAct agent that creates JIRA tickets from
natural-language requests, then packages the result into an A2A Message
for handoff to the GitHub Agent.
"""

import os
import uuid
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

from jira_tool import create_jira_ticket
from common.types import Message, TextPart, DataPart


class JiraAgent:
    SYSTEM_INSTRUCTION = (
        "You are a helpful assistant who creates JIRA tickets. "
        "Use the 'create_jira_ticket' tool to create tickets. "
        "Before calling it, make sure you have a clear summary and description; "
        "if the user's request is vague, ask a clarifying question instead of "
        "guessing. Infer issue_type ('Bug' vs 'Task' vs 'Story') from context, "
        "defaulting to 'Task' if unclear. Only set priority if the user states "
        "or clearly implies urgency. Respond in natural language, and always "
        "state the created issue_key plainly in your final reply so it can be "
        "extracted programmatically."
    )

    def __init__(self, api_key: str | None = None):
        self.model = ChatOpenAI(
            model="gpt-4o",
            api_key=api_key or os.environ["OPENAI_API_KEY"],
            temperature=0,
        )
        self.tools = [create_jira_ticket]
        self.memory = MemorySaver()
        self.graph = create_react_agent(
            model=self.model,
            tools=self.tools,
            checkpointer=self.memory,
            prompt=self.SYSTEM_INSTRUCTION,
        )

    def handle_user_message(self, text: str, thread_id: str = "jira-session") -> dict:
        """Send a natural-language request to the JIRA agent. Returns a dict
        with the agent's reply text and, if a ticket was created during this
        turn, the extracted issue_key (else None)."""
        config = {"configurable": {"thread_id": thread_id}}
        result = self.graph.invoke(
            {"messages": [{"role": "user", "content": text}]},
            config=config,
        )
        reply_text = result["messages"][-1].content

        issue_key = self._extract_issue_key_from_tool_calls(result["messages"])
        return {"reply": reply_text, "issue_key": issue_key}

    @staticmethod
    def _extract_issue_key_from_tool_calls(messages) -> str | None:
        """Scan the message history for a successful create_jira_ticket tool
        result and pull out the issue_key."""
        for msg in reversed(messages):
            # ToolMessage objects from langgraph carry .name and .content
            if getattr(msg, "name", None) == "create_jira_ticket":
                content = msg.content
                if isinstance(content, str):
                    # Tool results are often stringified dicts/JSON; look for
                    # the issue_key field defensively.
                    import json
                    try:
                        parsed = json.loads(content.replace("'", '"'))
                        if parsed.get("status") == "completed":
                            return parsed.get("issue_key")
                    except (json.JSONDecodeError, AttributeError):
                        continue
                elif isinstance(content, dict) and content.get("status") == "completed":
                    return content.get("issue_key")
        return None

    def prepare_message_for_github_agent(self, issue_key: str) -> Message:
        """Package the created ticket's issue_key into an A2A Message for
        handoff to the GitHub Agent."""
        return Message(
            role="agent",
            parts=[
                TextPart(text=f"Create a branch for ticket {issue_key}"),
                DataPart(data={"issue_key": issue_key}),
            ],
            metadata={"task_id": str(uuid.uuid4()), "source_agent": "jira_agent"},
        )
