"""
Shared types for AutoGen compatibility.

This module contains the shared data structures used across the autogen system
to avoid circular imports.
"""

from typing import Literal
from pydantic import BaseModel


class CMMessage(BaseModel):
    """Collaboration manager message structure"""
    model_config = {"extra": "ignore"}
    content: str
    source: str = "system"


class CMMetadata(BaseModel):
    """Collaboration manager metadata structure"""
    model_config = {"extra": "ignore"}
    status: Literal["running", "completed", "terminated"] | None = None
    termination_reason: str | None = None
    conversation_history: list[CMMessage] | None = None
    last_agent: str | None = None
    total_turns: int | None = None


class CMResult(BaseModel):
    """Collaboration manager result structure"""
    model_config = {"extra": "ignore"}
    messages: list[CMMessage] = []
    last_response: str | None = None
    last_agent: str | None = None
    metadata: CMMetadata = CMMetadata()
