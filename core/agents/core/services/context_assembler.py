#!/usr/bin/env python3
"""
Context Assembler v2 - Single Assembly Point

This module provides the only place that merges multiple sources into a
neutral context dict. It enforces clean separation of concerns by not
doing any formatting or injection (handled by ContextBuilder).
"""

class ContextAssembler:
    def __init__(self, sessions, history, memory):
        self.sessions, self.history, self.memory = sessions, history, memory

    def assemble(self, session_id: str, agent_id: str, *, extras: dict | None = None) -> dict:
        # Use the actual SessionManager methods that exist
        try:
            # Get agent history and shared history
            agent_history = self.sessions.get_agent_history(session_id, agent_id)
            shared_history = self.sessions.get_shared_history(session_id)
            collaboration_context = self.sessions.get_collaboration_context(session_id)
            turn_number = self.sessions.get_turn(session_id, agent_id)
            
            # Extract agent metadata if available
            agent = extras.get("agent") if extras else None
            agent_meta = {}
            if agent:
                agent_meta = {
                    "name": getattr(agent, "name", "unknown"),
                    "role": getattr(agent, "role", None),
                    "goal": getattr(agent, "goal", None),
                    "backstory": getattr(agent, "backstory", None)
                }
            
            # Extract services if available
            services = extras.get("services", {}) if extras else {}
            svc = {}
            if services:
                svc = services.copy()
                # Add agent metadata to services for convenience
                if agent_meta:
                    svc["agent_meta"] = agent_meta
            
            # Build context using available data
            context = {
                "core": {
                    "agent_id": agent_id,
                    "session_id": session_id,
                    "turn_number": turn_number,
                    "collaboration_context": collaboration_context
                },
                "history": agent_history + shared_history,
                "memory": collaboration_context,  # Use collaboration context as memory
                # Add fields that BaseAgent.compose_prompt() expects
                "user_text": collaboration_context.get("user_request", ""),
                "input": extras.get("input_payload", {}) if extras else {},
                "meta": {
                    "mode": extras.get("mode", "workflow") if extras else "workflow",
                    "role": agent_meta.get("role"),
                    "goal": agent_meta.get("goal"),
                    "backstory": agent_meta.get("backstory"),
                    "session_id": session_id,
                    "turn_number": turn_number,
                    "workflow_context": collaboration_context.get("workflow_context"),
                    "iteration_count": collaboration_context.get("iteration_count", 0),
                    "streaming": extras.get("mode") == "stream" if extras else False,
                },
                "state": extras.get("state", {}) if extras else {},
                # Inject services if available
                "svc": svc,
                **(extras or {})
            }
            
            return context
            
        except Exception as e:
            # Fallback to minimal context if SessionManager methods fail
            return {
                "core": {"agent_id": agent_id, "session_id": session_id},
                "history": [],
                "memory": {},
                "user_text": "",
                "input": {},
                "meta": {
                    "mode": extras.get("mode", "workflow") if extras else "workflow",
                    "role": None,
                    "goal": None,
                    "backstory": None,
                    "session_id": session_id,
                    "turn_number": 1,
                    "workflow_context": {},
                    "iteration_count": 0,
                    "streaming": False,
                },
                "state": {},
                "svc": extras.get("services", {}) if extras else {},
                **(extras or {})
            }


