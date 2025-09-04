"""
Collaboration Configuration - Lean configuration system for collaboration patterns

This module provides a lean configuration system for collaboration patterns,
leveraging our existing Pydantic validation infrastructure while avoiding
AutoGen's over-engineered complexity.
"""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field, field_validator
from core.frameworks.autogen.collaboration.constants import (
    DEFAULT_PATTERN_TYPE, DEFAULT_MAX_TURNS, DEFAULT_MAX_SELECTOR_ATTEMPTS,
    DEFAULT_START_INDEX, MIN_MAX_TURNS, MIN_MAX_SELECTOR_ATTEMPTS,
    MAX_MAX_SELECTOR_ATTEMPTS, MIN_START_INDEX, AVAILABLE_PATTERN_TYPES,
    PATTERN_TYPE_ROUND_ROBIN, PATTERN_TYPE_SELECTOR, PATTERN_TYPE_SWARM
)

# Default selector prompt (lifted from AutoGen but simplified)
DEFAULT_SELECTOR_PROMPT = """You are in a role play game. The following roles are available:
{roles}.
Read the following conversation. Then select the next role from {participants} to play. Only return the role.

{history}

Read the above conversation. Then select the next role from {participants} to play. Only return the role.
"""


class RoundRobinConfig(BaseModel):
    """Configuration for RoundRobin collaboration pattern."""
    
    start_index: int = Field(default=DEFAULT_START_INDEX, ge=MIN_START_INDEX, description="Starting agent index")
    cycle_reset: bool = Field(default=False, description="Reset cycle on completion")
    
    @field_validator('start_index')
    @classmethod
    def validate_start_index(cls, v):
        if v < MIN_START_INDEX:
            raise ValueError(f"start_index must be at least {MIN_START_INDEX}")
        return v


class SelectorConfig(BaseModel):
    """Configuration for Selector collaboration pattern."""
    
    selector_prompt: str = Field(default=DEFAULT_SELECTOR_PROMPT, description="Prompt for AI speaker selection")
    allow_repeated_speaker: bool = Field(default=False, description="Allow same speaker in consecutive turns")
    max_selector_attempts: int = Field(default=DEFAULT_MAX_SELECTOR_ATTEMPTS, ge=MIN_MAX_SELECTOR_ATTEMPTS, le=MAX_MAX_SELECTOR_ATTEMPTS, description="Maximum AI selection attempts")
    selector_agent_config: Dict[str, Any] = Field(default_factory=dict, description="Configuration for selector agent")
    
    @field_validator('selector_prompt')
    @classmethod
    def validate_selector_prompt(cls, v):
        required_fields = ['{roles}', '{participants}', '{history}']
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Selector prompt must contain {field}")
        return v


class SwarmConfig(BaseModel):
    """Configuration for Swarm collaboration pattern."""
    
    initial_speaker: Optional[str] = Field(default=None, description="Initial speaker (defaults to first agent)")
    handoff_validation: bool = Field(default=True, description="Validate handoff message targets")
    
    @field_validator('initial_speaker')
    @classmethod
    def validate_initial_speaker(cls, v):
        if v is not None and v.strip() == "":
            raise ValueError("initial_speaker cannot be empty string")
        return v


class CollaborationConfig(BaseModel):
    """
    Lean collaboration configuration system.
    
    This configuration system provides standardized configuration for collaboration
    patterns while avoiding AutoGen's over-engineered complexity. It leverages
    our existing Pydantic validation infrastructure and follows our config patterns.
    """
    
    # Core collaboration settings
    pattern_type: str = Field(description="Collaboration pattern (round_robin, selector, swarm)")
    agents: List[str] = Field(description="List of agent names to collaborate")
    max_turns: int = Field(default=DEFAULT_MAX_TURNS, ge=MIN_MAX_TURNS, description="Maximum collaboration turns")
    
    # Pattern-specific settings
    pattern_config: Dict[str, Any] = Field(default_factory=dict, description="Pattern-specific configuration")
    
    # Termination settings
    termination_keywords: List[str] = Field(default_factory=list, description="Keywords that end collaboration")
    
    # Integration settings
    session_name: Optional[str] = Field(default=None, description="Human-readable session name (e.g., workflow name)")
    session_id: Optional[str] = Field(default=None, description="Unique session identifier (UUID)")
    
    # Display and logging
    debug_mode: bool = Field(default=False, description="Enable debug logging")
    
    @field_validator('pattern_type')
    @classmethod
    def validate_pattern_type(cls, v):
        if v not in AVAILABLE_PATTERN_TYPES:
            raise ValueError(f"Invalid pattern_type: {v}. Valid: {AVAILABLE_PATTERN_TYPES}")
        return v
    
    @field_validator('agents')
    @classmethod
    def validate_agents(cls, v):
        if len(v) < 1:
            raise ValueError("At least one agent required")
        if len(set(v)) != len(v):
            raise ValueError("Agent names must be unique")
        return v
    
    @field_validator('max_turns')
    @classmethod
    def validate_max_turns(cls, v):
        if v < 1:
            raise ValueError("max_turns must be at least 1")
        return v
    
    def get_pattern_config(self) -> Dict[str, Any]:
        """
        Get pattern-specific configuration with validation.
        
        Returns:
            Dict[str, Any]: Validated pattern-specific configuration
            
        Raises:
            ValueError: If pattern configuration is invalid
        """
        if self.pattern_type == PATTERN_TYPE_ROUND_ROBIN:
            return RoundRobinConfig(**self.pattern_config).model_dump()
        elif self.pattern_type == PATTERN_TYPE_SELECTOR:
            return SelectorConfig(**self.pattern_config).model_dump()
        elif self.pattern_type == PATTERN_TYPE_SWARM:
            return SwarmConfig(**self.pattern_config).model_dump()
        else:
            raise ValueError(f"Unknown pattern type: {self.pattern_type}")
    
    def validate_pattern_config(self) -> None:
        """
        Validate pattern-specific configuration.
        
        Raises:
            ValueError: If pattern configuration is invalid
        """
        try:
            self.get_pattern_config()
        except Exception as e:
            raise ValueError(f"Invalid {self.pattern_type} configuration: {e}")
    
    def to_session_state(self) -> Dict[str, Any]:
        """
        Convert configuration to session state format.
        
        Returns:
            Dict[str, Any]: Session state dictionary
        """
        pattern_config = self.get_pattern_config()
        
        session_state = {
            "session_name": self.session_name,
            "session_id": self.session_id,
            "pattern_type": self.pattern_type,
            "agents": self.agents,
            "max_turns": self.max_turns,
            "turn_number": 0,
            "conversation_history": [],
            "status": "active",
            "debug_mode": self.debug_mode,
            "termination_keywords": self.termination_keywords,
            **pattern_config
        }
        
        # Pattern-specific initialization
        if self.pattern_type == PATTERN_TYPE_ROUND_ROBIN:
            session_state["current_index"] = pattern_config.get("start_index", DEFAULT_START_INDEX)
        elif self.pattern_type == PATTERN_TYPE_SWARM:
            session_state["current_speaker"] = pattern_config.get("initial_speaker")
        
        return session_state
    
    @classmethod
    def from_session_state(cls, session_state: Dict[str, Any]) -> 'CollaborationConfig':
        """
        Create configuration from session state.
        
        Args:
            session_state: Session state dictionary
            
        Returns:
            CollaborationConfig: Configuration object
        """
        # Extract pattern-specific config
        pattern_config = {}
        if session_state.get("pattern_type") == PATTERN_TYPE_ROUND_ROBIN:
            pattern_config = {
                "start_index": session_state.get("current_index", DEFAULT_START_INDEX),
                "cycle_reset": session_state.get("cycle_reset", False)
            }
        elif session_state.get("pattern_type") == PATTERN_TYPE_SELECTOR:
            pattern_config = {
                "selector_prompt": session_state.get("selector_prompt", DEFAULT_SELECTOR_PROMPT),
                "allow_repeated_speaker": session_state.get("allow_repeated_speaker", False),
                "max_selector_attempts": session_state.get("max_selector_attempts", DEFAULT_MAX_SELECTOR_ATTEMPTS),
                "selector_agent_config": session_state.get("selector_agent_config", {})
            }
        elif session_state.get("pattern_type") == PATTERN_TYPE_SWARM:
            pattern_config = {
                "initial_speaker": session_state.get("current_speaker"),
                "handoff_validation": session_state.get("handoff_validation", True)
            }
        
        return cls(
            pattern_type=session_state.get("pattern_type", DEFAULT_PATTERN_TYPE),
            agents=session_state.get("agents", []),
            max_turns=session_state.get("max_turns", DEFAULT_MAX_TURNS),
            pattern_config=pattern_config,
            session_name=session_state.get("session_name"),
            session_id=session_state.get("session_id"),
            termination_keywords=session_state.get("termination_keywords", []),
            debug_mode=session_state.get("debug_mode", False)
        )
    
    def __str__(self) -> str:
        """String representation of configuration."""
        return f"CollaborationConfig(pattern_type={self.pattern_type}, agents={self.agents}, max_turns={self.max_turns})"
    
    def __repr__(self) -> str:
        """Detailed string representation of configuration."""
        return f"CollaborationConfig(pattern_type='{self.pattern_type}', agents={self.agents}, max_turns={self.max_turns}, pattern_config={self.pattern_config})"


def create_collaboration_config(
    pattern_type: str,
    agents: List[str],
    max_turns: int = DEFAULT_MAX_TURNS,
    pattern_config: Optional[Dict[str, Any]] = None,
    session_name: Optional[str] = None,
    session_id: Optional[str] = None,
    termination_keywords: Optional[List[str]] = None,
    debug_mode: bool = False
) -> CollaborationConfig:
    """
    Create collaboration configuration with sensible defaults.
    
    Args:
        pattern_type: Collaboration pattern type
        agents: List of agent names
        max_turns: Maximum collaboration turns
        pattern_config: Pattern-specific configuration
        session_name: Human-readable session name
        session_id: Session ID for resuming
        termination_keywords: Keywords that end collaboration
        debug_mode: Enable debug logging
        
    Returns:
        CollaborationConfig: Validated configuration object
        
    Raises:
        ValueError: If configuration is invalid
    """
    config = CollaborationConfig(
        pattern_type=pattern_type,
        agents=agents,
        max_turns=max_turns,
        pattern_config=pattern_config or {},
        session_name=session_name,
        session_id=session_id,
        termination_keywords=termination_keywords or [],
        debug_mode=debug_mode
    )
    
    # Validate pattern-specific configuration
    config.validate_pattern_config()
    
    # Use logger for system debugging instead of display
    from core.tools.logging.core.manager import get_logger
    logger = get_logger()
    logger.emit("debug", message=f"Created collaboration config: {config}")
    
    return config


def validate_collaboration_config(config_dict: Dict[str, Any]) -> bool:
    """
    Validate collaboration configuration dictionary.
    
    Args:
        config_dict: Configuration dictionary to validate
        
    Returns:
        bool: True if valid, raises ValueError if invalid
    """
    try:
        config = CollaborationConfig(**config_dict)
        config.validate_pattern_config()
        return True
    except Exception as e:
        raise ValueError(f"Invalid collaboration configuration: {e}")


# Example configurations for common use cases
EXAMPLE_CONFIGS = {
    "round_robin_simple": {
        "pattern_type": "round_robin",
        "agents": ["agent1", "agent2", "agent3"],
        "max_turns": 5
    },
    "selector_ai": {
        "pattern_type": "selector",
        "agents": ["designer", "coder", "qa"],
        "max_turns": 10,
        "pattern_config": {
            "allow_repeated_speaker": False,
            "max_selector_attempts": 3
        }
    },
    "swarm_handoff": {
        "pattern_type": "swarm",
        "agents": ["coordinator", "specialist1", "specialist2"],
        "max_turns": 15,
        "pattern_config": {
            "handoff_validation": True
        }
    }
} 