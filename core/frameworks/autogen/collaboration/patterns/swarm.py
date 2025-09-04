"""
Swarm Pattern - Agent-driven handoff collaboration

This module implements the Swarm collaboration pattern, lifted directly
from AutoGen's SwarmGroupChatManager.select_speaker() algorithm and
adapted for our lean architecture.
"""

from typing import List, Dict, Any, Optional
from core.frameworks.autogen.collaboration.patterns.base_pattern import BasePattern, PatternError
from core.frameworks.autogen.collaboration.base.agent_message import AgentMessage, MessageType

from core.tools.logging.core.manager import get_logger


class SwarmPattern(BasePattern):
    """
    Swarm collaboration pattern - agents hand off control via HandoffMessage.
    
    This implementation is lifted directly from AutoGen's SwarmGroupChatManager
    select_speaker() method (lines 79-91), adapted for our session state approach.
    
    Pattern: Agent A → HandoffMessage → Agent B → HandoffMessage → Agent C...
    """
    
    def __init__(self, session_state: Dict[str, Any], config: Optional[Dict[str, Any]] = None):
        """
        Initialize Swarm pattern with session state and optional configuration.
        
        Args:
            session_state: Session state dictionary containing collaboration state
            config: Optional pattern configuration dictionary
        """
        super().__init__(session_state, config)
        
        # Initialize current speaker if not present (AutoGen's _current_speaker)
        if "current_speaker" not in self.session_state:
            self.session_state["current_speaker"] = None
            get_logger().emit("debug", message="Initialized Swarm current_speaker to None", category="swarm")
    
    async def next_agent(self, agents: List[str], current_state: Optional[Dict[str, Any]] = None, **kwargs) -> tuple[str, Dict[str, Any]]:
        """
        Select next agent based on handoff messages.
        
        This method is lifted directly from AutoGen's SwarmGroupChatManager
        select_speaker() implementation (lines 79-91), adapted for stateless operation.
        
        ```python
        # AutoGen's proven algorithm
        if len(thread) == 0:
            return [self._current_speaker]
        for message in reversed(thread):
            if isinstance(message, HandoffMessage):
                self._current_speaker = message.target
                # The latest handoff message should always target a valid participant.
                assert self._current_speaker in self._participant_names
                return [self._current_speaker]
        return self._current_speaker
        ```
        
        Args:
            agents: List of available agent names
            current_state: Current pattern state (optional, defaults to empty dict)
            
        Returns:
            tuple[str, Dict[str, Any]]: (selected_agent_name, updated_state)
            
        Raises:
            PatternError: If no agents available or selection fails
        """
        # Validate agent list
        self.validate_agents(agents)
        
        # Get current state (default to empty dict)
        current_state = current_state or {}
        conversation_history = current_state.get("conversation_history", [])
        current_speaker = current_state.get("current_speaker")
        
        # Handle single agent case
        if len(agents) == 1:
            get_logger().emit("debug", message="Single agent available", category="swarm", agent=agents[0])
            return agents[0], {"current_speaker": agents[0]}
        
        # AutoGen's core algorithm: If no conversation history, return current speaker
        if len(conversation_history) == 0:
            if not current_speaker:
                # Initialize with first agent (AutoGen's _current_speaker = self._participant_names[0])
                current_speaker = agents[0]
                get_logger().emit("debug", message="Swarm initialized", category="swarm", agent=current_speaker)
            return current_speaker, {"current_speaker": current_speaker}
        
        # AutoGen's core algorithm: Look for handoff messages in reverse order
        for message in reversed(conversation_history):
            # Check if this is a handoff message (using our AgentMessage format)
            if (isinstance(message, dict) and 
                message.get("message_type") == MessageType.HANDOFF.value):
                
                target_agent = message.get("target_agent")
                if target_agent and target_agent in agents:
                    # AutoGen's core logic: Update current speaker and return
                    # AutoGen's assertion: The latest handoff message should always target a valid participant
                    assert target_agent in agents, f"Handoff target {target_agent} not in valid agents {agents}"
                    get_logger().emit("debug", message="Handoff detected", category="swarm", target_agent=target_agent)
                    return target_agent, {"current_speaker": target_agent}
                else:
                    get_logger().emit("debug", message="Invalid handoff target", category="swarm", target_agent=target_agent)
        
        # AutoGen's core logic: No handoff message found, continue with current speaker
        if current_speaker and current_speaker in agents:
            get_logger().emit("debug", message="Continuing with current speaker", category="swarm", agent=current_speaker)
            return current_speaker, {"current_speaker": current_speaker}
        else:
            # Fallback to first agent (AutoGen's initialization pattern)
            fallback_agent = agents[0]
            get_logger().emit("debug", message="Fallback to first agent", category="swarm", agent=fallback_agent)
            return fallback_agent, {"current_speaker": fallback_agent}
    
    def validate_handoff_message(self, message: AgentMessage, agents: List[str]) -> None:
        """
        Validate handoff message for Swarm pattern.
        
        Based on AutoGen's validate_group_state() method (lines 47-75).
        
        Args:
            message: Handoff message to validate
            agents: List of valid agent names
            
        Raises:
            PatternError: If handoff target is invalid
        """
        if message.message_type == MessageType.HANDOFF:
            target = message.target_agent
            if target not in agents:
                raise PatternError(
                    f"Handoff target '{target}' is not a valid participant. "
                    f"Valid agents: {agents}. "
                    "If you are resuming Swarm with a new HandoffMessage make sure to set the target to a valid participant."
                )
    
    def validate_group_state(self, messages: List[Dict[str, Any]] | None = None) -> None:
        """
        Validate the start messages for the group chat.
        
        Based on AutoGen's validate_group_state() method (lines 47-75).
        
        Args:
            messages: List of messages to validate
            
        Raises:
            PatternError: If validation fails
        """
        # Check if any of the start messages is a handoff message
        if messages:
            for message in messages:
                if (isinstance(message, dict) and 
                    message.get("message_type") == MessageType.HANDOFF.value):
                    
                    target = message.get("target_agent")
                    agents = self.session_state.get("agents", [])
                    if target not in agents:
                        raise PatternError(
                            f"The target {target} is not one of the participants {agents}. "
                            "If you are resuming Swarm with a new HandoffMessage make sure to set the target to a valid participant."
                        )
                    return
        
        # Check if there is a handoff message in the thread that is not targeting a valid participant
        conversation_history = self.session_state.get("conversation_history", [])
        agents = self.session_state.get("agents", [])
        
        for existing_message in reversed(conversation_history):
            if (isinstance(existing_message, dict) and 
                existing_message.get("message_type") == MessageType.HANDOFF.value):
                
                target = existing_message.get("target_agent")
                if target not in agents:
                    raise PatternError(
                        f"The existing handoff target {target} is not one of the participants {agents}. "
                        "If you are resuming Swarm with a new task make sure to include in your task "
                        "a HandoffMessage with a valid participant as the target. For example, if you are "
                        "resuming from a HandoffTermination, make sure the new task is a HandoffMessage "
                        "with a valid participant as the target."
                    )
                # The latest handoff message should always target a valid participant.
                # Do not look past the latest handoff message.
                return
    
    def get_current_speaker(self) -> str | None:
        """Get the current speaker from session state."""
        return self.session_state.get("current_speaker")
    
    def set_current_speaker(self, agent_name: str) -> None:
        """Set the current speaker in session state."""
        self.session_state["current_speaker"] = agent_name
        get_logger().emit("debug", message="Current speaker set", category="swarm", agent=agent_name)
    
    def reset(self) -> Dict[str, Any]:
        """
        Reset the swarm pattern state.
        
        Based on AutoGen's SwarmGroupChatManager.reset() method (lines 77-82).
        
        Returns:
            Dict[str, Any]: Reset state dictionary
        """
        # AutoGen's reset logic: Reset turn counter, clear message thread, reset current speaker
        agents = self.session_state.get("agents", [])
        current_speaker = agents[0] if agents else None
        
        reset_state = {
            "turn_number": 0,
            "conversation_history": [],
            "current_speaker": current_speaker
        }
        
        get_logger().emit("debug", message="Swarm pattern reset", category="swarm", 
                  turn_number=0, conversation_history=[], 
                  current_speaker=current_speaker)
        
        return reset_state
    
    def get_handoff_history(self) -> List[Dict[str, Any]]:
        """
        Get history of handoff messages.
        
        Returns:
            List[Dict[str, Any]]: List of handoff messages from conversation history
        """
        conversation_history = self.session_state.get("conversation_history", [])
        handoff_messages = []
        
        for message in conversation_history:
            if (isinstance(message, dict) and 
                message.get("message_type") == MessageType.HANDOFF.value):
                handoff_messages.append(message)
        
        return handoff_messages
    
    def should_continue(self, turn_number: int, max_turns: int) -> bool:
        """Check if collaboration should continue."""
        return turn_number < max_turns
    
    def save_state(self) -> Dict[str, Any]:
        """
        Save current swarm state.
        
        Based on AutoGen's save_state() method (lines 84-90).
        
        Returns:
            Dict[str, Any]: Current state dictionary
        """
        return {
            "message_thread": self.session_state.get("conversation_history", []),
            "current_turn": self.session_state.get("turn_number", 0),
            "current_speaker": self.session_state.get("current_speaker"),
            "agents": self.session_state.get("agents", [])
        }
    
    def load_state(self, state: Dict[str, Any]) -> None:
        """
        Load swarm state.
        
        Based on AutoGen's load_state() method (lines 92-96).
        
        Args:
            state: State dictionary to load
        """
        self.session_state["conversation_history"] = state.get("message_thread", [])
        self.session_state["turn_number"] = state.get("current_turn", 0)
        self.session_state["current_speaker"] = state.get("current_speaker")
        self.session_state["agents"] = state.get("agents", [])
        
        get_logger().emit("debug", message="Swarm state loaded", category="swarm", 
                  turn=self.session_state['turn_number'], 
                  speaker=self.session_state['current_speaker'])
    
    def __str__(self) -> str:
        """String representation of pattern."""
        current_speaker = self.session_state.get("current_speaker", "None")
        return f"{self.__class__.__name__}(current_speaker={current_speaker})"
    
    def __repr__(self) -> str:
        """Detailed string representation of pattern."""
        return f"{self.__class__.__name__}(session_state={self.session_state})" 