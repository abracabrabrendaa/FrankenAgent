"""
Base Pattern - Abstract base class for collaboration patterns

This module defines the interface for collaboration patterns, lifted from
AutoGen's proven group chat manager patterns and adapted for our lean architecture.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from core.frameworks.autogen.collaboration.exceptions import PatternError


class BasePattern(ABC):
    """
    Abstract base class for collaboration patterns.
    
    This interface is based on AutoGen's BaseGroupChatManager.select_speaker()
    method, adapted for our lean architecture and session state management.
    """
    
    def __init__(self, session_state: Dict[str, Any], config: Optional[Dict[str, Any]] = None):
        """
        Initialize pattern with session state and optional configuration.
        
        Args:
            session_state: Session state dictionary containing collaboration state
            config: Optional pattern configuration dictionary
        """
        self.session_state = session_state
        self.config = config or {}
        # [migrated] removed get_display() - use logger.emit instead
    
    @abstractmethod
    async def next_agent(self, agents: List[str], current_state: Optional[Dict[str, Any]] = None, **kwargs) -> tuple[str, Dict[str, Any]]:
        """
        Return agent name responsible for the next turn and updated state.
        
        This method is based on AutoGen's select_speaker() interface,
        adapted for stateless operation where state is passed in and returned.
        
        Args:
            agents: List of available agent names
            current_state: Current pattern state (optional, for stateless operation)
            
        Returns:
            tuple[str, Dict[str, Any]]: (selected_agent_name, updated_state)
            
        Raises:
            PatternError: If no agents available or selection fails
        """
        ...
    
    def should_continue(self, turn_number: int, max_turns: int) -> bool:
        """
        Determine if collaboration should continue.
        
        Based on AutoGen's termination logic from _base_group_chat_manager.py.
        
        Args:
            turn_number: Current turn number
            max_turns: Maximum number of turns allowed
            
        Returns:
            bool: True if collaboration should continue, False otherwise
        """
        if max_turns is None:
            return True
        return turn_number < max_turns
    
    def update_session_state(self, **kwargs) -> None:
        """
        Update session state with new values.
        
        Args:
            **kwargs: Key-value pairs to update in session state
        """
        self.session_state.update(kwargs)
        # [migrated] removed get_display() - use logger.emit instead
    
    def get_session_value(self, key: str, default: Any = None) -> Any:
        """
        Get value from session state with optional default.
        
        Args:
            key: Session state key
            default: Default value if key not found
            
        Returns:
            Any: Session state value or default
        """
        return self.session_state.get(key, default)
    
    def set_context_hook(self, context_hook: Any) -> None:
        """
        Set context management hook (optional method for patterns that need context).
        
        Args:
            context_hook: Context management hook instance
        """
        # Default implementation does nothing
        # Subclasses can override to use context hooks
        pass
    
    def validate_agents(self, agents: List[str]) -> None:
        """
        Validate agent list for pattern requirements.
        
        Args:
            agents: List of agent names to validate
            
        Raises:
            PatternError: If agent list is invalid
        """
        if not agents:
            raise PatternError("No agents available for pattern selection")
        
        if not isinstance(agents, list):
            raise PatternError("Agents must be a list")
        
        if len(agents) == 0:
            raise PatternError("Agent list cannot be empty")
    
    def __str__(self) -> str:
        """String representation of pattern."""
        return f"{self.__class__.__name__}(session_id={self.session_state.get('session_id', 'unknown')})"
    
    def __repr__(self) -> str:
        """Detailed string representation of pattern."""
        return f"{self.__class__.__name__}(session_state={self.session_state})" 