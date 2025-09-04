#!/usr/bin/env python3
"""
Context Assembler Service - Wrapper around assemble_ctx function

Provides a standardized .build() interface for the executor while keeping
the existing assemble_ctx function unchanged.
"""

from core.agents.core.services.context_assembler import ContextAssembler
from typing import Dict, Any


class ContextAssemblerService:
    """Service wrapper around assemble_ctx function with .build() method"""
    
    async def build(self, **kwargs) -> Dict[str, Any]:
        """
        Build context using ContextAssembler.
        
        Args:
            **kwargs: Arguments from executor including sessions, history, memory, etc.
            
        Returns:
            Assembled context dict
        """
        # Extract the parameters that ContextAssembler actually needs
        sessions = kwargs.get("sessions")
        history = kwargs.get("history", None)  # May not be provided
        memory = kwargs.get("memory", None)    # May not be provided
        
        if not sessions:
            raise ValueError("ContextAssembler requires 'sessions' parameter")
        
        # Create ContextAssembler with required parameters
        assembler = ContextAssembler(sessions, history, memory)
        
        # Extract parameters for the assemble method
        session_id = kwargs.get("session_id", "default")
        agent = kwargs.get("agent")
        agent_id = agent.name if agent else "unknown"
        
        # Extract services and other extras
        extras = {
            "agent": agent,
            "mode": kwargs.get("mode", "workflow"),
            "input_payload": kwargs.get("input_payload", {}),
            "state": kwargs.get("state", {}),
            "services": kwargs.get("services", {}),
            "overrides": kwargs.get("overrides", {})
        }
        
        # Build context using the assembler
        context = assembler.assemble(session_id, agent_id, extras=extras)
        
        return context
