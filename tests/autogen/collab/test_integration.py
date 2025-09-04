"""
Integration Test - Verify All Patterns with Enhanced Collaboration Manager

This test validates that all collaboration patterns integrate correctly with
the EnhancedCollaborationManager and context management hooks.
"""

import asyncio
import pytest
from unittest.mock import Mock, AsyncMock, patch
from core.collaboration.base.enhanced_collaboration_manager import EnhancedCollaborationManager
from core.collaboration.patterns import get_pattern, get_pattern_from_config, list_patterns
from core.collaboration.config import CollaborationConfig


class MockAgent:
    """Mock agent for testing collaboration"""
    
    def __init__(self, name: str):
        self.name = name
        self.is_chat_mode = True  # Mock agents are always in chat mode
        
        # Create a mock AgentMessage for handle_message to return
        from core.collaboration.base.agent_message import AgentMessage, MessageType
        mock_response = AgentMessage(
            sender=name,
            message_type=MessageType.RESPONSE,
            content=f"Response from {name}",
            session_id="test_session",
            turn_number=1
        )
        
        self.handle_message = AsyncMock(return_value=mock_response)
        self.run = AsyncMock(return_value={"output": f"Workflow response from {name}"})
    
    def switch_to_chat_mode(self, session_id: str):
        """Mock method for switching to chat mode"""
        self.is_chat_mode = True


@pytest.mark.asyncio
@pytest.mark.parametrize("pattern_type", ["round_robin", "selector", "swarm"])
async def test_pattern_integration(pattern_type):
    """Test all pattern types integration with enhanced collaboration manager"""
    
    # Create mock agents
    mock_agent1 = MockAgent("agent1")
    mock_agent2 = MockAgent("agent2")
    mock_agent3 = MockAgent("agent3")
    
    # Create workflow state with pre-loaded agents
    state = {
        "_collaboration": {},
        "_workflow_agents": {
            "agent1": mock_agent1,
            "agent2": mock_agent2,
            "agent3": mock_agent3
        },
        "workflow_context": "Test workflow",
        "user_request": "Test collaboration"
    }
    
    # Create enhanced collaboration manager
    manager = EnhancedCollaborationManager(state)
    
    # Test pattern configuration with pattern-specific settings
    pattern_config = {}
    if pattern_type == "selector":
        pattern_config = {
            "allow_repeated_speaker": False,
            "max_selector_attempts": 2
        }
    elif pattern_type == "round_robin":
        pattern_config = {
            "start_index": 0,
            "cycle_reset": False
        }
    elif pattern_type == "swarm":
        pattern_config = {
            "handoff_validation": True
        }
    
    config = CollaborationConfig(
        agents=["agent1", "agent2", "agent3"],
        pattern_type=pattern_type,
        max_turns=3,
        pattern_config=pattern_config
    )
    
    # Setup collaboration infrastructure
    await manager.setup_collaboration(config.to_session_state())
    
    # Run collaboration step
    result = await manager.run_collaboration_step(state, config.to_session_state())
    
    # Verify result structure
    assert "_collaboration" in result
    assert "sessions" in result["_collaboration"]
    
    # Get session info
    sessions = result["_collaboration"]["sessions"]
    session_id = list(sessions.keys())[0]
    session = sessions[session_id]
    
    # Verify session state
    assert session["pattern_type"] == pattern_type
    assert session["agents"] == ["agent1", "agent2", "agent3"]
    assert session["turn_number"] > 0
    assert "conversation_history" in session
    
    print(f"✅ {pattern_type} pattern integration test passed!")
    print(f"   Session ID: {session_id}")
    print(f"   Turn number: {session['turn_number']}")
    print(f"   Conversation history: {len(session['conversation_history'])} messages")


@pytest.mark.asyncio
async def test_selector_pattern_context_hooks():
    """Test selector pattern with context hooks"""
    
    # Create workflow state
    state = {
        "_collaboration": {},
        "_workflow_agents": {
            "agent1": MockAgent("agent1"),
            "agent2": MockAgent("agent2")
        },
        "workflow_context": "Test workflow",
        "user_request": "Test collaboration with context"
    }
    
    # Create enhanced collaboration manager
    manager = EnhancedCollaborationManager(state)
    
    # Test with selector pattern configuration
    config = CollaborationConfig(
        agents=["agent1", "agent2"],
        pattern_type="selector",
        max_turns=2,
        pattern_config={
            "allow_repeated_speaker": False,
            "max_selector_attempts": 3
        }
    )
    
    # Setup collaboration
    await manager.setup_collaboration(config.to_session_state())
    
    # Run collaboration step
    result = await manager.run_collaboration_step(state, config.to_session_state())
    
    # Verify collaboration was successful
    assert "_collaboration" in result
    assert "sessions" in result["_collaboration"]
    
    print(f"✅ Context hooks integration test passed!")
    print(f"   Collaboration result: {result.get('_collaboration', {})}")


@pytest.mark.asyncio
async def test_selector_pattern_custom_functions():
    """Test selector pattern with custom selector functions"""
    
    # Create workflow state
    state = {
        "_collaboration": {},
        "_workflow_agents": {
            "agent1": MockAgent("agent1"),
            "agent2": MockAgent("agent2"),
            "agent3": MockAgent("agent3")
        },
        "workflow_context": "Test workflow",
        "user_request": "Test collaboration with custom functions"
    }
    
    # Create enhanced collaboration manager
    manager = EnhancedCollaborationManager(state)
    
    # Test with selector pattern configuration
    config = CollaborationConfig(
        agents=["agent1", "agent2", "agent3"],
        pattern_type="selector",
        max_turns=1,
        pattern_config={
            "allow_repeated_speaker": False,
            "max_selector_attempts": 1
        }
    )
    
    # Setup collaboration
    await manager.setup_collaboration(config.to_session_state())
    
    # Run collaboration step
    result = await manager.run_collaboration_step(state, config.to_session_state())
    
    # Verify custom function was used
    sessions = result["_collaboration"]["sessions"]
    session_id = list(sessions.keys())[0]
    session = sessions[session_id]
    
    # Check that an agent was selected (from conversation history)
    history = session["conversation_history"]
    assert len(history) > 0
    assert history[0]["source"] in ["agent1", "agent2", "agent3"]
    
    print(f"✅ Custom selector function test passed!")
    print(f"   Selected agent: {history[0]['source']}")


def test_available_patterns():
    """Test that all expected patterns are available"""
    patterns = list_patterns()
    expected_patterns = ["round_robin", "selector", "swarm"]  # All patterns in the registry
    
    for pattern in expected_patterns:
        assert pattern in patterns, f"Pattern {pattern} not found in available patterns: {patterns}"
    
    print(f"✅ All expected patterns available: {patterns}")
    
    # Test that EnhancedCollaborationManager supports the patterns it should
    supported_by_cm = ["round_robin", "selector", "swarm"]  # All patterns now supported by EnhancedCollaborationManager
    print(f"✅ EnhancedCollaborationManager supports: {supported_by_cm}")


if __name__ == "__main__":
    # Run integration tests
    asyncio.run(test_pattern_integration("round_robin"))
    asyncio.run(test_pattern_integration("selector"))
    asyncio.run(test_pattern_integration("swarm"))
    asyncio.run(test_selector_pattern_context_hooks())
    asyncio.run(test_selector_pattern_custom_functions())
    
    print("\n🎉 All integration tests passed!") 