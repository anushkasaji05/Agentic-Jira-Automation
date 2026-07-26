"""
common/types.py

Standardized A2A (Agent-to-Agent) type system, following Google's A2A
protocol structure: Messages contain Parts, which carry either
human-readable text or machine-readable structured data.
"""

import uuid
from pydantic import BaseModel, Field
from typing import Literal, List, Union, Annotated, Any, Optional


class TextPart(BaseModel):
    """Plain human-readable text content within a Message."""
    type: Literal["text"] = "text"
    text: str
    metadata: Optional[dict[str, Any]] = None


class DataPart(BaseModel):
    """Structured, machine-readable data within a Message."""
    type: Literal["data"] = "data"
    data: dict[str, Any]
    metadata: Optional[dict[str, Any]] = None


class FilePart(BaseModel):
    """Binary data reference within a Message (e.g. an image or file URL)."""
    type: Literal["file"] = "file"
    file_url: str
    mime_type: Optional[str] = None
    metadata: Optional[dict[str, Any]] = None


Part = Annotated[Union[TextPart, DataPart, FilePart], Field(discriminator="type")]


class Message(BaseModel):
    """A single communication turn between a client ('user') and an agent ('agent')."""
    role: Literal["user", "agent"]
    parts: List[Part]
    metadata: Optional[dict[str, Any]] = None


class Artifact(BaseModel):
    """An output produced by an agent as the result of a Task, e.g. a created
    ticket or branch."""
    name: str
    parts: List[Part]
    metadata: Optional[dict[str, Any]] = None


class TaskStatus(BaseModel):
    state: Literal["submitted", "working", "completed", "failed"]
    message: Optional[Message] = None


class Task(BaseModel):
    """The core unit of work passed between agents."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    status: TaskStatus
    artifacts: List[Artifact] = Field(default_factory=list)


class AgentCard(BaseModel):
    """Metadata describing an agent's capabilities, used for discovery."""
    name: str
    description: str
    capabilities: List[str]
    endpoint: Optional[str] = None
