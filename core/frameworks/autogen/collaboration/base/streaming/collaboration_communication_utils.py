"""
Collaboration Communication Utilities

Handles message routing setup, subscriptions, and result merging for collaboration.
"""

from typing import Dict, Any
from core.frameworks.autogen.collaboration.base.streaming.message_router import MessageRouter
from core.frameworks.autogen.collaboration.base.streaming.agent_container import AgentContainer
from core.frameworks.autogen.collaboration.base.agent_message import AgentMessage


class CollaborationCommunicationUtils:
    """Utilities for collaboration communication infrastructure."""
    
    @staticmethod
    def setup_subscriptions(message_router: MessageRouter, agent_containers: Dict[str, AgentContainer]) -> None:
        """Setup message router subscriptions for all agent containers."""
        for agent_name, container in agent_containers.items():
            message_router.subscribe_to_group(agent_name, container.handle_message)
            message_router.subscribe_to_manager(agent_name, container.handle_message)
    
    @staticmethod
    def setup_agent_containers(agents: Dict[str, Any], message_router: MessageRouter) -> Dict[str, AgentContainer]:
        """Setup agent containers with message routing."""
        agent_containers = {}
        for agent_name, agent in agents.items():
            topic = message_router.register_agent(agent_name)
            container = AgentContainer(agent, topic, agent_name)
            agent_containers[agent_name] = container
        return agent_containers
    
    @staticmethod
    def merge_collaboration_result(response: AgentMessage, wf_state: Dict[str, Any], 
                                 agent_name: str, session_id: str, sessions) -> Dict[str, Any]:
        """Merge collaboration result into workflow state."""
        # Create a new state dict to avoid modifying the original
        merged_state = wf_state.copy()
        
        # Ensure collaboration section exists
        if "_collaboration" not in merged_state:
            merged_state["_collaboration"] = {}
        
        session_data = sessions.get_history(session_id)
        meta = sessions.get_meta(session_id)
        
        # Add collaboration-specific fields
        merged_state["_collaboration"]["sessions"] = {
            session_id: {
                "pattern_type": meta.get("pattern_type", "unknown"),
                "agents": meta.get("agents", []),
                "turn_number": sessions.get_turn(session_id, agent_name),
                "conversation_history": session_data["shared"],
                "status": meta.get("status", "running")
            }
        }
        merged_state[f"{agent_name}_collaboration_output"] = str(response.content)
        
        return merged_state
    
    @staticmethod
    def get_or_create_session(config: Dict[str, Any], sessions) -> str:
        """Get or create session ID using SessionManager."""
        if sessions is None:
            raise RuntimeError("SessionManager not initialized.")
        
        session_id = sessions.ensure_session(config.get("session_id"))
        
        # Update session meta with config details for patterns
        from core.frameworks.autogen.collaboration.constants import DEFAULT_PATTERN_TYPE, DEFAULT_MAX_TURNS
        sessions.update_meta(session_id, {
            "pattern_type": config.get("pattern_type", DEFAULT_PATTERN_TYPE),
            "agents": config.get("agents", []),
            "max_turns": config.get("max_turns", DEFAULT_MAX_TURNS)
        })
        return session_id

