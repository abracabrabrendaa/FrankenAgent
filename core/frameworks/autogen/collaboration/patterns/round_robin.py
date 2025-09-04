"""
RoundRobin Pattern - Sequential turn-taking collaboration

This module implements the RoundRobin collaboration pattern, lifted directly
from AutoGen's RoundRobinGroupChatManager.select_speaker() algorithm and
adapted for our stateless architecture.
"""

from typing import List, Dict, Any, Optional
from core.frameworks.autogen.collaboration.patterns.base_pattern import BasePattern
from core.tools.logging.core.manager import get_logger

class RoundRobinPattern(BasePattern):
    """
    RoundRobin collaboration pattern - cycles through agents in order.
    
    This implementation is lifted directly from AutoGen's RoundRobinGroupChatManager
    select_speaker() method (lines 67-75), adapted for stateless operation.
    
    Pattern: A → B → C → A → B → C...
    """
    
    def __init__(self, session_state: Dict[str, Any], config: Optional[Dict[str, Any]] = None):
        """
        Initialize RoundRobin pattern with session state and optional configuration.
        
        Args:
            session_state: Session state dictionary containing collaboration state
            config: Optional pattern configuration dictionary
        """
        super().__init__(session_state, config)
    
    async def next_agent(self, agents: List[str], current_state: Optional[Dict[str, Any]] = None, **kwargs) -> tuple[str, Dict[str, Any]]:
        """
        Select next agent in round-robin fashion.
        
        This method is lifted directly from AutoGen's RoundRobinGroupChatManager
        select_speaker() implementation, adapted for stateless operation:
        
        ```python
        # AutoGen's proven algorithm
        current_speaker_index = self._next_speaker_index
        self._next_speaker_index = (current_speaker_index + 1) % len(self._participant_names)
        current_speaker = self._participant_names[current_speaker_index]
        return current_speaker
        ```
        
        Args:
            agents: List of available agent names
            current_state: Current pattern state (optional, defaults to {"current_index": 0})
            
        Returns:
            tuple[str, Dict[str, Any]]: (selected_agent_name, updated_state)
            
        Raises:
            PatternError: If no agents available
        """
        # Validate agent list
        self.validate_agents(agents)
        
        # Handle single agent case (AutoGen handles this implicitly)
        if len(agents) == 1:
            get_logger().emit("debug", message=f"Single agent available: {agents[0]}", category="pattern")
            return agents[0], {"current_index": 0}
        
        # Get current index from passed state (default to 0 if not provided)
        current_state = current_state or {}
        current_index = current_state.get("current_index", 0)
        
        # Select agent using modulo (AutoGen's proven algorithm)
        selected_agent = agents[current_index % len(agents)]
        
        # Calculate updated state for next turn
        updated_state = {"current_index": current_index + 1}
        
        get_logger().emit("debug", message=f"RoundRobin selected agent: {selected_agent} (index {current_index % len(agents)} of {len(agents)})", category="pattern")
        
        return selected_agent, updated_state
    
    def reset(self) -> Dict[str, Any]:
        """
        Reset the round-robin pattern state.
        
        Based on AutoGen's RoundRobinGroupChatManager.reset() method.
        
        Returns:
            Dict[str, Any]: Reset state
        """
        get_logger().emit("debug", message="Reset RoundRobin current_index to 0", category="pattern")
        return {"current_index": 0}
    
    def get_current_cycle_info(self) -> dict:
        """
        Get information about the current round-robin cycle.
        
        Returns:
            dict: Current cycle information
        """
        current_state = self.session_state.get("current_index", 0)
        from core.frameworks.autogen.collaboration.constants import PATTERN_TYPE_ROUND_ROBIN
        return {
            "current_index": current_state,
            "pattern_type": PATTERN_TYPE_ROUND_ROBIN
        } 