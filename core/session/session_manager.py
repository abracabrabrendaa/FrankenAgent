#!/usr/bin/env python3
"""
SessionManager - Centralized session management for agent collaboration

This module provides a unified session management system that tracks both
per-agent chat history and shared collaboration history.
"""

from collections import defaultdict
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
import uuid


@dataclass
class SessionData:
    per_agent: Dict[str, List[str]] = field(default_factory=lambda: defaultdict(list))
    turns: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    meta: Dict[str, Any] = field(default_factory=dict)
    shared: List[Dict[str, Any]] = field(default_factory=list)
    collaboration_context: Dict[str, Any] = field(default_factory=dict)


class SessionManager:
    """
    Tracks both per-agent chat history and shared collaboration history.
    """

    def __init__(self):
        # session_id → SessionData
        self._sessions: Dict[str, SessionData] = {}

    def _get(self, session_id: str) -> SessionData:
        return self._sessions.setdefault(session_id, SessionData())

    # Session lifecycle
    def ensure_session(self, session_id: Optional[str]) -> str:
        """Ensure a session exists; create if needed and return id."""
        sid = session_id or str(uuid.uuid4())
        self._get(sid)
        return sid

    # Per-agent history
    def add_agent_message(self, session_id: str, agent_name: str, message: str):
        sess = self._get(session_id)
        sess.per_agent[agent_name].append(message)
        # keep last N if you want

    def get_agent_history(self, session_id: str, agent_name: str) -> List[str]:
        """Return formatted lines for the given agent ("Agent: content")."""
        raw = self._get(session_id).per_agent.get(agent_name, [])
        return [f"{agent_name}: {m}" for m in raw]

    # Shared history
    def add_shared(self, session_id: str, source: str, content: str, role: str = "assistant"):
        sess = self._get(session_id)
        sess.shared.append({"source": source, "content": content, "role": role})

    def get_shared_history(self, session_id: str) -> List[Dict[str, str]]:
        return list(self._get(session_id).shared) 

    # Turn tracking
    def get_turn(self, session_id: str, agent_name: str) -> int:
        return int(self._get(session_id).turns.get(agent_name, 0))

    def increment_turn(self, session_id: str, agent_name: str) -> int:
        sess = self._get(session_id)
        sess.turns[agent_name] = int(sess.turns.get(agent_name, 0)) + 1
        return sess.turns[agent_name]

    def get_total_turns(self, session_id: str) -> int:
        """Approximate global turn count based on shared entries."""
        return len(self._get(session_id).shared)

    # Collaboration context management
    def get_collaboration_context(self, session_id: str) -> Dict[str, Any]:
        """Get current collaboration context for the session."""
        return dict(self._get(session_id).collaboration_context)

    def update_collaboration_context(self, session_id: str, context: Dict[str, Any]) -> None:
        """Update collaboration context for the session."""
        sess = self._get(session_id)
        sess.collaboration_context.update(context or {})

    def extract_collaboration_context(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract minimal collaboration context from workflow state.
        
        Returns only essential context needed for agent collaboration,
        avoiding state bloat and complexity.
        """
        return {
            "goal": state.get("goal"),
            "workflow_context": state.get("workflow_context"),
            "user_request": state.get("user_request"),
            "iteration_count": state.get("iteration_count", 0)
        }

    # Meta helpers
    def get_meta(self, session_id: str) -> Dict[str, Any]:
        return dict(self._get(session_id).meta)

    def update_meta(self, session_id: str, meta: Dict[str, Any]) -> None:
        sess = self._get(session_id)
        sess.meta.update(meta or {})

    # Clearing
    def clear(self, session_id: str) -> None:
        if session_id in self._sessions:
            self._sessions[session_id] = SessionData()

    def delete(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    def get_history(self, session_id: str) -> Dict[str, Any]:
        sess = self._get(session_id)
        return {
            "shared": list(sess.shared),
            "per_agent": {k: list(v) for k, v in sess.per_agent.items()},
            "turns": dict(sess.turns),
            "meta": dict(sess.meta),
            "collaboration_context": dict(sess.collaboration_context),
        }