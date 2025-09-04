"""
AutoGen-compatible message types for agent communication.

This module provides simplified versions of AutoGen message classes
that work with our existing system.
"""

import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, Literal, Mapping
from pydantic import BaseModel, Field


class BaseMessage(BaseModel, ABC):
    """Abstract base class for all message types."""

    @abstractmethod
    def to_text(self) -> str:
        """Convert the message content to a string-only representation."""
        ...

    def dump(self) -> Mapping[str, Any]:
        """Convert the message to a JSON-serializable dictionary."""
        return self.model_dump(mode="json")

    @classmethod
    def load(cls, data: Mapping[str, Any]) -> "BaseMessage":
        """Create a message from a dictionary of JSON-serializable data."""
        return cls.model_validate(data)


class BaseChatMessage(BaseMessage, ABC):
    """Abstract base class for chat messages."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    """Unique identifier for this message."""

    source: str
    """The name of the agent that sent this message."""

    metadata: Dict[str, Any] = Field(default_factory=dict)
    """Additional metadata about the message."""

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    """The time when the message was created."""

    @abstractmethod
    def to_model_text(self) -> str:
        """Convert the content of the message to text-only representation."""
        ...


class BaseTextChatMessage(BaseChatMessage, ABC):
    """Base class for all text-only BaseChatMessage types."""

    content: str

    def to_text(self) -> str:
        """Convert the message content to a string-only representation."""
        return self.content

    def to_model_text(self) -> str:
        """Convert the content of the message to text-only representation."""
        return self.content


class BaseAgentEvent(BaseMessage, ABC):
    """Base class for agent events."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    """Unique identifier for this event."""

    source: str
    """The name of the agent that sent this message."""

    metadata: Dict[str, Any] = Field(default_factory=dict)
    """Additional metadata about the message."""

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    """The time when the message was created."""


class TextMessage(BaseTextChatMessage):
    """A text message with string-only content."""

    type: Literal["TextMessage"] = "TextMessage"
    
    # Enhanced metadata support for streaming chunks
    metadata: Dict[str, Any] = Field(default_factory=dict)
    """Additional metadata including streaming information like msg_id, delta_index, etc."""


class ThoughtEvent(BaseAgentEvent):
    """An event signaling the thought process of a model."""

    content: str
    """The thought process of the model."""

    type: Literal["ThoughtEvent"] = "ThoughtEvent"

    def to_text(self) -> str:
        """Convert the event content to a string-only representation."""
        return f"Thought: {self.content}" 