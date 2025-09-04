"""
Collaboration Session Utilities

Handles pattern creation, management, and session state operations.
"""

from typing import Dict, Any
from core.frameworks.autogen.collaboration.patterns.dynamic_registry import create_pattern


class CollaborationSessionUtils:
    """Utilities for collaboration session and pattern management."""
    
    @staticmethod
    def get_or_create_pattern(config: Dict[str, Any], session_id: str, sessions) -> Any:
        """Get existing pattern or create new one from config."""
        if sessions is None:
            raise RuntimeError("SessionManager not initialized.")
        
        # Check if pattern already exists in session meta
        meta = sessions.get_meta(session_id)
        existing_pattern = meta.get("pattern_instance")
        
        if existing_pattern is not None:
            return existing_pattern
        
        # Create new pattern
        pattern = CollaborationSessionUtils.create_pattern_from_config(config, session_id, sessions)
        
        # Store pattern instance in session meta
        sessions.update_meta(session_id, {"pattern_instance": pattern})
        return pattern
    
    @staticmethod
    def create_pattern_from_config(config: Dict[str, Any], session_id: str, sessions) -> Any:
        """Create pattern from config using dynamic registry."""
        config_dict = config
        from core.frameworks.autogen.collaboration.constants import DEFAULT_PATTERN_TYPE
        pattern_type = config_dict.get("pattern_type", DEFAULT_PATTERN_TYPE)
        agents = config_dict.get("agents", [])
        from core.frameworks.autogen.collaboration.constants import DEFAULT_MAX_TURNS
        max_turns = config_dict.get("max_turns", DEFAULT_MAX_TURNS)
        
        if sessions is not None:
            try:
                sessions.update_meta(session_id, {
                    "pattern_type": pattern_type, 
                    "agents": agents, 
                    "max_turns": max_turns
                })
            except Exception:
                pass
        
        session_state = {"session_id": session_id}
        
        # Use dynamic registry to create pattern
        pattern = create_pattern(pattern_type, session_state, config_dict)
        return pattern
    
    @staticmethod
    def update_session_state(sessions, session_id: str, agent_name: str, 
                           response_content: str, shared_content: str) -> None:
        """Update session state with new messages and increment turn."""
        if sessions is None:
            return
        
        # Add agent message
        sessions.add_agent_message(session_id, agent_name, response_content)
        
        # Add shared message
        sessions.add_shared(session_id, agent_name, shared_content)
        
        # Increment turn
        sessions.increment_turn(session_id, agent_name)

    @staticmethod
    def get_ordered_agents(config: Dict[str, Any], containers: Dict[str, Any]) -> list[str]:
        """
        Determine agent order for selection: prefer config order, filter by available containers.
        Falls back to available container keys if config order is empty.
        """
        cfg_agents = (config or {}).get("agents") or []
        available = list(containers.keys())
        ordered = [name for name in cfg_agents if name in available]
        return ordered or available

    @staticmethod
    def build_selection_ctx(sessions, session_id: str, extra: Dict[str, Any] | None = None) -> Dict[str, Any]:
        """
        Build the minimal context dict for pattern selection, including current_turn
        and any persisted pattern_state from session meta.
        """
        ctx: Dict[str, Any] = {}
        if sessions is not None:
            try:
                meta = sessions.get_meta(session_id)
                ctx.update(meta.get("pattern_state", {}) or {})
                ctx["current_turn"] = sessions.get_total_turns(session_id)
            except Exception:
                ctx["current_turn"] = 0
        if extra:
            ctx.update(extra)
        return ctx

    @staticmethod
    def persist_pattern_state(sessions, session_id: str, state: Dict[str, Any] | None) -> None:
        """Persist updated pattern state into session meta."""
        if sessions is None:
            return
        try:
            sessions.update_meta(session_id, {"pattern_state": state or {}})
        except Exception:
            pass

    @staticmethod
    def prepare_turn_input(sessions, session_id: str, agent_name: str, fallback_goal: str) -> str:
        """
        Determine the input content for the current agent turn.

        - First turn: return the definitive goal (fallback_goal)
        - Subsequent turns: return the most recent shared message from another agent
        - Fallbacks: return fallback_goal
        """
        if sessions is None:
            return fallback_goal
        try:
            total_turns = sessions.get_total_turns(session_id)
            
            if total_turns <= 0:
                return fallback_goal
            
            # Check shared history
            shared = sessions.get_shared_history(session_id) or []
            
            for msg in reversed(shared):
                src = msg.get("source")
                if src and src != agent_name:
                    content = str(msg.get("content", ""))
                    return content
            
            return fallback_goal
        except Exception as e:
            return fallback_goal

