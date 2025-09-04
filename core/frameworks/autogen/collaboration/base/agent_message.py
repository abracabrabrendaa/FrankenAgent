#!/usr/bin/env python3
"""
AgentMessage Schema - Core message structure for agent communication

This module defines the universal message schema that enables agent-to-agent collaboration
while preserving workflow state and supporting future memory integration.
"""

from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import Dict, Any, Optional, Literal, List
from enum import Enum
import uuid


class MessageType(str, Enum):
    """Types of messages agents can send"""
    QUERY = "query"           # Agent asking/requesting
    RESPONSE = "response"     # Agent answering/providing
    HANDOFF = "handoff"       # Agent passing control
    SYSTEM = "system"         # System messages/errors
    TERMINATE = "terminate"   # End conversation


class HandoffType(str, Enum):
    """How control is passed between agents"""
    SEQUENTIAL = "sequential"     # RoundRobin style
    SELECTIVE = "selective"       # AI chooses next
    AUTONOMOUS = "autonomous"     # Agent chooses
    CONDITIONAL = "conditional"   # Based on conditions


class AgentMessage(BaseModel):
    """Core message structure for agent communication"""
    
    # Core identification
    message_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique message identifier")
    sender: str = Field(description="Agent name/ID")
    role: Literal["agent", "system"] = Field(default="agent", description="Message sender role")
    message_type: MessageType = Field(description="Type of message")
    
    # Content
    content: Any = Field(description="Actual message content (can be string, dict, or any structured data)")
    content_type: Literal["text", "code", "data"] = Field(default="text", description="Content format")
    
    # Context and state
    context: Dict[str, Any] = Field(default_factory=dict, description="Workflow context/metadata")
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Collaboration session ID")
    turn_number: int = Field(default=0, description="Position in conversation")
    
    # Handoff control
    handoff_type: Optional[HandoffType] = Field(default=None, description="Type of handoff if applicable")
    target_agent: Optional[str] = Field(default=None, description="Who to hand off to")
    handoff_reason: Optional[str] = Field(default=None, description="Why the handoff")
    
    # Metadata
    timestamp: datetime = Field(default_factory=datetime.now, description="When message was created")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Agent confidence (0-1)")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional data")
    
    # Memory hints (for your coding system project)
    requires_memory: bool = Field(default=False, description="Does this need to be remembered?")
    memory_priority: float = Field(default=0.5, ge=0.0, le=1.0, description="How important to remember (0-1)")
    memory_tags: List[str] = Field(default_factory=list, description="Tags for memory system")
    
    @field_validator('confidence', 'memory_priority')
    @classmethod
    def validate_float_range(cls, v):
        """Validate float fields are in 0-1 range"""
        if not 0.0 <= v <= 1.0:
            raise ValueError("Value must be between 0.0 and 1.0")
        return v
    
    @field_validator('turn_number')
    @classmethod
    def validate_turn_number(cls, v):
        """Validate turn number is non-negative"""
        if v < 0:
            raise ValueError("Turn number must be non-negative")
        return v
    
    def create_response(self, agent_name: str, content: str, **kwargs) -> "AgentMessage":
        """Helper to create a response to this message"""
        return AgentMessage(
            sender=agent_name,
            message_type=MessageType.RESPONSE,
            content=content,
            context=self.context,  # Preserve context
            session_id=self.session_id,  # Same session
            turn_number=self.turn_number + 1,
            **kwargs
        )
    
    def create_handoff(self, agent_name: str, target: str, reason: str, handoff_type: HandoffType = HandoffType.AUTONOMOUS, **kwargs) -> "AgentMessage":
        """Helper to create a handoff message"""
        return AgentMessage(
            sender=agent_name,
            message_type=MessageType.HANDOFF,
            content=f"Handing off to {target}: {reason}",
            handoff_type=handoff_type,
            target_agent=target,
            handoff_reason=reason,
            context=self.context,
            session_id=self.session_id,
            turn_number=self.turn_number + 1,
            **kwargs
        )
    
    def extract_workflow_state(self) -> Dict[str, Any]:
        """Extract only workflow-relevant state for LangGraph compatibility"""
        return {
            'session_id': self.session_id,
            'turn_number': self.turn_number,
            'context': self.context,
            'confidence': self.confidence,
            'message_type': self.message_type.value,
            'sender': self.sender
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return self.model_dump()
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentMessage":
        """Create from dictionary"""
        return cls(**data)


# Usage examples for testing and documentation
if __name__ == "__main__":
    # Example 1: Simple query
    msg = AgentMessage(
        sender="CodingManager",
        message_type=MessageType.QUERY,
        content="What's the current architecture of our auth system?"
    )
    
    # Example 2: Response with memory hints
    response = msg.create_response(
        agent_name="Researcher",
        content="The auth system uses JWT tokens with Redis session store...",
        requires_memory=True,
        memory_priority=0.8,
        memory_tags=["architecture", "auth", "jwt"]
    )
    
    # Example 3: Handoff
    handoff = response.create_handoff(
        agent_name="Researcher",
        target="Engineer",
        reason="Need implementation details for the Redis integration"
    )
    
    print(f"Query: {msg.content}")
    print(f"Response: {response.content}")
    print(f"Handoff: {handoff.content}") 