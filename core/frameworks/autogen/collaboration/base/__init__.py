"""
Collaboration Base Module

This module provides the core collaboration infrastructure including
message routing, agent containers, and enhanced collaboration management.
"""

from core.frameworks.autogen.collaboration.base.streaming.message_router import MessageRouter, MessageDelivery
from core.frameworks.autogen.collaboration.base.streaming.agent_container import AgentContainer, AgentResponse
from core.frameworks.autogen.collaboration.base.enhanced_collaboration_manager import EnhancedCollaborationManager
__all__ = [
    # Core collaboration manager
    "EnhancedCollaborationManager",
    
    # Message routing system
    "MessageRouter",
    "MessageDelivery",
    
    # Agent container system
    "AgentContainer", 
    "AgentResponse",
    
] 