"""
github_agent.py

The GitHub Agent: a LangGraph ReAct agent specialized in creating GitHub
branches. It receives A2A Messages (typically from the JIRA Agent) and
extracts structured data (the issue_key) from the message's DataPart.
"""

import os
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

from github_tool import create_github_branch
from common.types import Message, TextPart, DataPart


class GitHubAgent:
    SYSTEM_INSTRUCTION = (
        "You are a specialized agent for creating GitHub branches. "
        "Use the 'create_github_branch' tool to create a branch for the "
        "given issue_key. Use branch_prefix 'feature' unless told otherwise. "
        "Respond in natural language confirming the branch name and URL, "
        "or reporting the error plainly if creation failed."
    )

    def __init__(self, api_key: str | None = None):
        self.model = ChatOpenAI(
            model="gpt-4o",
            api_key=api_key or os.environ["OPENAI_API_KEY"],
            temperature=0,
        )
        self.tools = [create_github_branch]
        self.memory = MemorySaver()
        self.graph = create_react_agent(
            model=self.model,
            tools=self.tools,
            checkpointer=self.memory,
            prompt=self.SYSTEM_INSTRUCTION,
        )

    def handle_message(self, message: Message, thread_id: str = "github-session") -> Message:
        """Process an incoming A2A Message: extract the issue_key from its
        DataPart, ask the agent to create a matching branch, and return the
        result as a new A2A Message."""

        issue_key = next(
            (p.data.get("issue_key") for p in message.parts if p.type == "data"),
            None,
        )
        if not issue_key:
            return Message(
                role="agent",
                parts=[TextPart(text="No issue_key found in the incoming message; cannot create a branch.")],
                metadata={"task_completed": False},
            )

        # Also pass along any human-readable instruction text, for context.
        instruction_text = next(
            (p.text for p in message.parts if p.type == "text"),
            f"Create a branch for ticket {issue_key}",
        )

        config = {"configurable": {"thread_id": thread_id}}
        result = self.graph.invoke(
            {"messages": [{"role": "user", "content": instruction_text}]},
            config=config,
        )
        reply_text = result["messages"][-1].content

        task_completed = self._tool_call_succeeded(result["messages"])

        return Message(
            role="agent",
            parts=[TextPart(text=reply_text)],
            metadata={"task_completed": task_completed, "issue_key": issue_key},
        )

    @staticmethod
    def _tool_call_succeeded(messages) -> bool:
        import json
        for msg in reversed(messages):
            if getattr(msg, "name", None) == "create_github_branch":
                content = msg.content
                if isinstance(content, str):
                    try:
                        parsed = json.loads(content.replace("'", '"'))
                        return parsed.get("status") == "completed"
                    except (json.JSONDecodeError, AttributeError):
                        return False
                elif isinstance(content, dict):
                    return content.get("status") == "completed"
        return False
