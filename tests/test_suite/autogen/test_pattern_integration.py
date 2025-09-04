#!/usr/bin/env python3
"""
Pattern Integration Tests - Collaboration Pattern Functionality

This test suite focuses on collaboration pattern integration:
- Round-robin pattern behavior
- Selector pattern with AI-powered selection
- Swarm pattern with handoff logic
- Pattern configuration and state management

Tests the actual pattern implementations with the collaboration system.
"""

import asyncio
from typing import Any, Dict, List
from unittest.mock import AsyncMock

import pytest

from core.frameworks.autogen.collaboration.base.enhanced_collaboration_manager import EnhancedCollaborationManager
from core.frameworks.autogen.collaboration.config import CollaborationConfig
from core.frameworks.autogen.collaboration.patterns import get_pattern, list_patterns
from core.frameworks.autogen.collaboration.patterns.round_robin import RoundRobinPattern
from core.frameworks.autogen.collaboration.patterns.selector import SelectorPattern
from core.frameworks.autogen.collaboration.patterns.swarm import SwarmPattern


class MockAgent:
    """Mock agent for testing collaboration patterns."""
    
    def __init__(self, name: str):
        self.name = name
        self.is_chat_mode = True
        self.call_count = 0
        
        # Create a mock AgentMessage for handle_message to return
        from core.frameworks.autogen.collaboration.base.agent_message import AgentMessage, MessageType
        mock_response = AgentMessage(
            sender=name,
            message_type=MessageType.RESPONSE,
            content=f"Response from {name}",
            session_id="test_session",
            turn_number=1
        )
        
        self.handle_message = AsyncMock(return_value=mock_response)
        self.run = AsyncMock(return_value={"output": f"Workflow response from {name}"})
    
    def switch_to_chat_mode(self, session_id: str) -> None:
        """Mock method for switching to chat mode."""
        self.is_chat_mode = True


class MockSelectorAgent:
    """Mock selector agent for testing selector pattern."""
    
    def __init__(self, responses: List[str]):
        self.responses = responses
        self.call_count = 0
    
    async def run(self, inputs: Dict[str, Any]) -> Dict[str, str]:
        response = self.responses[self.call_count % len(self.responses)]
        self.call_count += 1
        return {"selected_agent": response}


@pytest.mark.asyncio
async def test_round_robin_pattern() -> None:
    """Test round-robin pattern with EnhancedCollaborationManager."""
    # Create mock agents
    mock_agent1 = MockAgent("agent1")
    mock_agent2 = MockAgent("agent2")
    mock_agent3 = MockAgent("agent3")
    
    # Create workflow state
    state = {
        "_collaboration": {},
        "_workflow_agents": {
            "agent1": mock_agent1,
            "agent2": mock_agent2,
            "agent3": mock_agent3
        },
        "workflow_context": "Test workflow",
        "user_request": "Test round-robin collaboration"
    }
    
    # Create enhanced collaboration manager
    manager = EnhancedCollaborationManager(state)
    
    # Configure round-robin pattern
    config = CollaborationConfig(
        agents=["agent1", "agent2", "agent3"],
        pattern_type="round_robin",
        max_turns=3,
        pattern_config={
            "start_index": 0,
            "cycle_reset": False
        }
    )
    
    # Setup collaboration infrastructure
    await manager.setup_collaboration(config.to_session_state())
    
    # Run collaboration step
    result = await manager.run_collaboration_step(state, config.to_session_state())
    
    # Verify result structure
    assert "_collaboration" in result
    assert "sessions" in result["_collaboration"]
    
    # Verify round-robin behavior
    session_info = result["_collaboration"]["sessions"].get("test_session")
    assert session_info is not None, "Session should be created"
    
    # Check that agents are properly registered
    assert manager.agent_containers, "Agent containers should be created"
    assert len(manager.agent_containers) == 3, "Should have 3 agent containers"


@pytest.mark.asyncio
async def test_selector_pattern() -> None:
    """Test selector pattern with AI-powered speaker selection."""
    # Create mock agents
    mock_agent1 = MockAgent("agent1")
    mock_agent2 = MockAgent("agent2")
    mock_agent3 = MockAgent("agent3")
    
    # Create workflow state
    state = {
        "_collaboration": {},
        "_workflow_agents": {
            "agent1": mock_agent1,
            "agent2": mock_agent2,
            "agent3": mock_agent3
        },
        "workflow_context": "Test workflow",
        "user_request": "Test selector collaboration"
    }
    
    # Create enhanced collaboration manager
    manager = EnhancedCollaborationManager(state)
    
    # Configure selector pattern
    config = CollaborationConfig(
        agents=["agent1", "agent2", "agent3"],
        pattern_type="selector",
        max_turns=3,
        pattern_config={
            "allow_repeated_speaker": False,
            "max_selector_attempts": 2
        }
    )
    
    # Setup collaboration infrastructure
    await manager.setup_collaboration(config.to_session_state())
    
    # Run collaboration step
    result = await manager.run_collaboration_step(state, config.to_session_state())
    
    # Verify result structure
    assert "_collaboration" in result
    assert "sessions" in result["_collaboration"]
    
    # Verify selector pattern setup
    session_info = result["_collaboration"]["sessions"].get("test_session")
    assert session_info is not None, "Session should be created"
    
    # Check that agents are properly registered
    assert manager.agent_containers, "Agent containers should be created"
    assert len(manager.agent_containers) == 3, "Should have 3 agent containers"


@pytest.mark.asyncio
async def test_swarm_pattern() -> None:
    """Test swarm pattern with handoff logic."""
    # Create mock agents
    mock_agent1 = MockAgent("agent1")
    mock_agent2 = MockAgent("agent2")
    mock_agent3 = MockAgent("agent3")
    
    # Create workflow state
    state = {
        "_collaboration": {},
        "_workflow_agents": {
            "agent1": mock_agent1,
            "agent2": mock_agent2,
            "agent3": mock_agent3
        },
        "workflow_context": "Test workflow",
        "user_request": "Test swarm collaboration"
    }
    
    # Create enhanced collaboration manager
    manager = EnhancedCollaborationManager(state)
    
    # Configure swarm pattern
    config = CollaborationConfig(
        agents=["agent1", "agent2", "agent3"],
        pattern_type="swarm",
        max_turns=3,
        pattern_config={
            "handoff_validation": True
        }
    )
    
    # Setup collaboration infrastructure
    await manager.setup_collaboration(config.to_session_state())
    
    # Run collaboration step
    result = await manager.run_collaboration_step(state, config.to_session_state())
    
    # Verify result structure
    assert "_collaboration" in result
    assert "sessions" in result["_collaboration"]
    
    # Verify swarm pattern setup
    session_info = result["_collaboration"]["sessions"].get("test_session")
    assert session_info is not None, "Session should be created"
    
    # Check that agents are properly registered
    assert manager.agent_containers, "Agent containers should be created"
    assert len(manager.agent_containers) == 3, "Should have 3 agent containers"


@pytest.mark.asyncio
async def test_pattern_factory_functions() -> None:
    """Test pattern factory functions work correctly."""
    # Test get_pattern function
    session_state = {"session_id": "test_session"}
    
    # Test round-robin pattern creation
    round_robin = get_pattern("round_robin", session_state)
    assert isinstance(round_robin, RoundRobinPattern)
    
    # Test selector pattern creation
    selector = get_pattern("selector", session_state)
    assert isinstance(selector, SelectorPattern)
    
    # Test swarm pattern creation
    swarm = get_pattern("swarm", session_state)
    assert isinstance(swarm, SwarmPattern)
    
    # Test pattern listing
    available_patterns = list_patterns()
    assert "round_robin" in available_patterns
    assert "selector" in available_patterns
    assert "swarm" in available_patterns


@pytest.mark.asyncio
async def test_pattern_configuration() -> None:
    """Test pattern configuration handling."""
    # Test round-robin configuration
    session_state = {"session_id": "test_session"}
    config = {"start_index": 2, "cycle_reset": True}
    
    pattern = RoundRobinPattern(session_state, config)
    # Verify pattern was created successfully
    assert pattern is not None
    
    # Test selector configuration
    config = {"allow_repeated_speaker": True, "max_attempts": 5}
    pattern = SelectorPattern(session_state, config)
    # Verify pattern was created successfully
    assert pattern is not None
    
    # Test swarm configuration
    config = {"handoff_validation": False}
    pattern = SwarmPattern(session_state, config)
    # Verify pattern was created successfully
    assert pattern is not None


@pytest.mark.asyncio
async def test_pattern_error_handling() -> None:
    """Test pattern error handling for invalid configurations."""
    session_state = {"session_id": "test_session"}
    
    # Test invalid pattern name
    with pytest.raises(ValueError, match="Unknown pattern"):
        get_pattern("invalid_pattern", session_state)
    
    # Test pattern with invalid config
    config = {"invalid_setting": "value"}
    pattern = RoundRobinPattern(session_state, config)
    # Should handle gracefully without crashing


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
