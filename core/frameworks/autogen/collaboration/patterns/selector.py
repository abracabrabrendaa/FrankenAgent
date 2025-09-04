"""
Selector Pattern - AI-powered speaker selection for collaboration

This implementation lifts core logic from AutoGen's SelectorGroupChatManager,
adapted for our lean architecture with modular context management hooks.
"""

import re
from typing import Dict, Any, List, Optional
from core.frameworks.autogen.collaboration.patterns.base_pattern import BasePattern, PatternError
# ContextManagementHook imported locally to avoid circular imports

from core.tools.logging.core.manager import get_logger

class SelectorPattern(BasePattern):
    """
    Selector Pattern - AI-powered speaker selection for collaboration.
    
    This implementation lifts core logic from AutoGen's SelectorGroupChatManager,
    providing intelligent speaker selection based on conversation context.
    """
    
    def __init__(self, session_state: Dict[str, Any], config: Dict[str, Any]):
        """
        Initialize selector pattern with session state and configuration.
        
        Args:
            session_state: Session state dictionary
            config: Pattern configuration
        """
        super().__init__(session_state, config)
        
        # AutoGen-inspired configuration
        self.allow_repeated_speaker = config.get("allow_repeated_speaker", False)
        self.max_attempts = config.get("max_selector_attempts", 3)
        
        # Custom selector function (AutoGen feature)
        self.selector_func = config.get("selector_func")
        self.candidate_func = config.get("candidate_func")
    

    
    async def next_agent(self, agents: List[str], current_state: Optional[Dict[str, Any]] = None, **kwargs) -> tuple[str, Dict[str, Any]]:
        """
        Select next agent using AI-powered selection with context.
        
        Args:
            agents: List of available agent names
            current_state: Current pattern state (optional, defaults to empty dict)
            **kwargs: Additional arguments including selector_agent
            
        Returns:
            tuple[str, Dict[str, Any]]: (selected_agent_name, updated_state)
            
        Raises:
            PatternError: If agent selection fails
        """
        try:
            # Extract selector_agent from kwargs
            selector_agent = kwargs.get("selector_agent")
            
            # Validate agents
            self.validate_agents(agents)
            
            # Log the selection attempt
            from core.tools.logging.core.manager import get_logger
            logger = get_logger()
            logger.debug(f"Selector pattern selecting from {len(agents)} agents", agents=agents)
            
            # Get current state (default to empty dict)
            current_state = current_state or {}
            previous_speaker = current_state.get("previous_speaker")
            conversation_history = current_state.get("conversation_history", [])
            
            # Filter candidates based on current state
            candidates = self._filter_candidates(agents, previous_speaker)
            
            if not candidates:
                raise PatternError("No valid candidates after filtering")
            
            # Use custom selector function if provided
            if self.selector_func:
                selected_agent = self.selector_func(candidates, self.session_state)
                if selected_agent not in candidates:
                    raise PatternError(f"Custom selector returned invalid agent: {selected_agent}")
                logger.debug(f"Custom selector chose: {selected_agent}")
            else:
                # Use AI-powered selection with passed conversation history
                if not selector_agent:
                    raise PatternError("SelectorAgent is required for AI-powered selection")
                selected_agent = await self._ai_select_speaker_with_context(candidates, conversation_history, previous_speaker, selector_agent)
            
            # Update state with selected agent
            updated_state = {"previous_speaker": selected_agent}
            
            logger.debug(f"Selector pattern chose: {selected_agent}")
            return selected_agent, updated_state
            
        except Exception as e:
            raise PatternError(f"Agent selection failed: {e}") from e
    
    async def _ai_select_speaker_with_context(self, candidates: List[str], conversation_history: List[Dict[str, Any]], previous_speaker: Optional[str] = None, selector_agent: Any = None) -> str:
        """AutoGen-style AI selection using the dedicated SelectorAgent with passed context"""
        # Get agent descriptions
        agent_names = candidates
        agent_descriptions = [self._get_agent_description(name) for name in agent_names]
        
        # Use the SelectorAgent to make the selection
        try:
            result = await selector_agent.run({
                "agent_names": agent_names,
                "agent_descriptions": agent_descriptions,
                "conversation_history": conversation_history,
                "previous_speaker": previous_speaker,
                "allow_repeated_speaker": self.allow_repeated_speaker,
                "max_attempts": self.max_attempts
            })
            
            selected_agent = result["selected_agent"]
            get_logger().emit("debug", message="SelectorAgent selected", category="selector", agent=selected_agent)
            return selected_agent
            
        except Exception as e:
            get_logger().emit("debug", message="SelectorAgent failed", category="selector", error=str(e))
            # Fallback logic
            if previous_speaker and previous_speaker in candidates:
                get_logger().emit("debug", message="Using fallback", category="selector", 
                          fallback_type="previous_speaker", agent=previous_speaker)
                return previous_speaker
            
            get_logger().emit("debug", message="Using fallback", category="selector", 
                      fallback_type="first_candidate", agent=candidates[0])
            return candidates[0]
    
    
    def _mentioned_agents(self, message_content: str, agent_names: List[str]) -> Dict[str, int]:
        """AutoGen's mention detection algorithm"""
        mentions: Dict[str, int] = {}
        
        for name in agent_names:
            # AutoGen's regex pattern for mention detection
            # Handle underscores as spaces and escaped underscores
            name_variants = [
                re.escape(name),
                re.escape(name.replace('_', ' ')),
                re.escape(name.replace('_', '\\_'))
            ]
            
            for variant in name_variants:
                pattern = rf'\b{variant}\b'
                matches = re.findall(pattern, message_content)
                if matches:
                    mentions[name] = len(matches)
                    break
        
        return mentions
    
    def _filter_candidates(self, agents: List[str], previous_speaker: Optional[str] = None) -> List[str]:
        """AutoGen-style candidate filtering"""
        # Use custom candidate function if provided
        if self.candidate_func:
            candidates = self.candidate_func(agents, self.session_state)
            if candidates and all(c in agents for c in candidates):
                return candidates
        
        # Default filtering: exclude previous speaker if not allowed
        if not self.allow_repeated_speaker and previous_speaker:
            filtered_candidates = [agent for agent in agents if agent != previous_speaker]
            get_logger().emit("debug", message="Candidates filtered", category="selector", 
                      excluded=previous_speaker, candidates=filtered_candidates)
            return filtered_candidates
        
        get_logger().emit("debug", message="No filtering applied", category="selector", candidates=agents)
        return agents
    
    def _get_agent_description(self, agent_name: str) -> str:
        """Get agent description for role building"""
        # Try to get from thread registry (current system)
        # Try to get from agent service (current system)
        try:
            from core.agents.core.services.agent_service import AgentService
            agent_service = AgentService()
            # Try to get agent description from service
            # For now, fall back to generic description
            pass
        except ImportError:
            pass
        
        # Fallback to generic description
        return f"Agent specialized in {agent_name.lower()} tasks"
    
    def should_continue(self, turn_number: int, max_turns: int) -> bool:
        """Check if collaboration should continue"""
        return turn_number < max_turns
    
    def update_session_state(self, **kwargs) -> None:
        """Update session state with new values."""
        self.session_state.update(kwargs)
    
    def get_session_value(self, key: str, default: Any = None) -> Any:
        """Get session value"""
        return self.session_state.get(key, default) 