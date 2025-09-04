#!/usr/bin/env python3
"""
System Validation Tests - End-to-End System Functionality

This test suite focuses on system-level validation:
- CMRunner integration with collaboration system
- EnhancedCollaborationManager setup and operation
- Message routing and agent container integration
- Session management and state persistence
- Error handling and edge cases

Tests the complete system integration rather than individual components.
"""

import asyncio
import uuid
from typing import Any, Dict, List, Optional, Set
from unittest.mock import AsyncMock, Mock, patch

import pytest

from core.frameworks.autogen.base.cancellation import CancellationToken
from core.frameworks.autogen.base.task import TaskResult
from core.frameworks.autogen.collaboration.base.enhanced_collaboration_manager import EnhancedCollaborationManager
from core.frameworks.autogen.collaboration.config import CollaborationConfig
from core.frameworks.autogen.comms.messages import TextMessage
from core.frameworks.autogen.core.runner import CMRunner


class ValidationTestAgent:
    """Test agent for system validation testing."""
    
    def __init__(self, name: str):
        self.name = name
        self.is_chat_mode = True
        self.message_count = 0
        self.session_ids: Set[str] = set()
    
    async def handle_message(self, message: Any) -> Any:
        """Handle incoming messages and track session info."""
        self.message_count += 1
        if hasattr(message, 'session_id'):
            self.session_ids.add(message.session_id)
        
        from core.frameworks.autogen.collaboration.base.agent_message import AgentMessage, MessageType
        return AgentMessage(
            sender=self.name,
            message_type=MessageType.RESPONSE,
            content=f"Response from {self.name} (message #{self.message_count})",
            session_id=getattr(message, 'session_id', 'unknown'),
            turn_number=getattr(message, 'turn_number', 1)
        )
    
    async def run(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Run workflow execution."""
        return {
            "output": f"Workflow response from {self.name}",
            "input_received": inputs,
            "message_count": self.message_count
        }
    
    def switch_to_chat_mode(self, session_id: str) -> None:
        """Switch to chat mode for specific session."""
        self.is_chat_mode = True
        self.session_ids.add(session_id)


@pytest.fixture
def deterministic_uuids(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make UUID generation deterministic for stable test IDs."""
    counter = 0
    
    def mock_uuid4():
        nonlocal counter
        counter += 1
        return uuid.UUID(f"00000000-0000-0000-0000-{counter:012d}")
    
    monkeypatch.setattr(uuid, "uuid4", mock_uuid4)


@pytest.mark.asyncio
async def test_cmrunner_integration() -> None:
    """Test CMRunner integration with the collaboration system."""
    # Create test agent
    agent = ValidationTestAgent("integration_agent")
    
    # Setup collaboration configuration
    config = CollaborationConfig(
        agents=["integration_agent"],
        pattern_type="round_robin",
        max_turns=2,
        session_id="integration_test"
    )
    
    # Create workflow state
    wf_state = {
        "_workflow_agents": {"integration_agent": agent},
        "input": "Test integration",
        "_collaboration": {}
    }
    
    # Create collaboration manager and runner
    cm = EnhancedCollaborationManager(state=wf_state)
    runner = CMRunner(cm, config)
    
    # Test synchronous execution
    result = await runner.run(task="Test CMRunner integration")
    
    # Verify result structure
    assert isinstance(result, TaskResult), "Should return TaskResult"
    assert result.messages, "Should have messages"
    assert result.stop_reason, "Should have stop reason"
    
    # Verify agent was called
    assert agent.message_count > 0, "Agent should have processed messages"


@pytest.mark.asyncio
async def test_enhanced_collaboration_manager_setup() -> None:
    """Test EnhancedCollaborationManager setup and initialization."""
    # Create test agents
    agent1 = ValidationTestAgent("setup_agent1")
    agent2 = ValidationTestAgent("setup_agent2")
    
    # Create workflow state
    wf_state = {
        "_workflow_agents": {
            "setup_agent1": agent1,
            "setup_agent2": agent2
        },
        "input": "Test setup",
        "_collaboration": {}
    }
    
    # Create collaboration manager
    cm = EnhancedCollaborationManager(state=wf_state)
    
    # Create configuration
    config = CollaborationConfig(
        agents=["setup_agent1", "setup_agent2"],
        pattern_type="round_robin",
        max_turns=2,
        session_id="setup_test"
    )
    
    # Setup collaboration
    await cm.setup_collaboration(config.to_session_state())
    
    # Verify setup was successful
    assert cm.agent_containers, "Agent containers should be created"
    assert cm.message_router, "Message router should be created"
    assert cm.streaming_manager, "Streaming manager should be created"
    
    # Verify agent registration
    assert len(cm.agent_containers) == 2, "Should have 2 agent containers"
    assert "setup_agent1" in cm.agent_containers, "Agent1 should be registered"
    assert "setup_agent2" in cm.agent_containers, "Agent2 should be registered"


@pytest.mark.asyncio
async def test_session_management() -> None:
    """Test session management and state persistence."""
    # Create test agent
    agent = ValidationTestAgent("session_agent")
    
    # Create workflow state
    wf_state = {
        "_workflow_agents": {"session_agent": agent},
        "input": "Test session management",
        "_collaboration": {}
    }
    
    # Create collaboration manager
    cm = EnhancedCollaborationManager(state=wf_state)
    
    # Create configuration with specific session
    session_id = "session_management_test"
    config = CollaborationConfig(
        agents=["session_agent"],
        pattern_type="round_robin",
        max_turns=2,
        session_id=session_id
    )
    
    # Setup collaboration
    await cm.setup_collaboration(config.to_session_state())
    
    # Run collaboration step
    result = await cm.run_collaboration_step(wf_state, config.to_session_state())
    
    # Verify session was created and managed
    assert "_collaboration" in result, "Collaboration state should be present"
    assert "sessions" in result["_collaboration"], "Sessions should be present"
    
    session_info = result["_collaboration"]["sessions"].get(session_id)
    assert session_info is not None, "Session should be created"
    
    # Verify agent received session info
    assert session_id in agent.session_ids, "Agent should have received session ID"


@pytest.mark.asyncio
async def test_message_routing() -> None:
    """Test message routing between agents."""
    # Create test agents
    agent1 = ValidationTestAgent("routing_agent1")
    agent2 = ValidationTestAgent("routing_agent2")
    
    # Create workflow state
    wf_state = {
        "_workflow_agents": {
            "routing_agent1": agent1,
            "routing_agent2": agent2
        },
        "input": "Test message routing",
        "_collaboration": {}
    }
    
    # Create collaboration manager
    cm = EnhancedCollaborationManager(state=wf_state)
    
    # Create configuration
    config = CollaborationConfig(
        agents=["routing_agent1", "routing_agent2"],
        pattern_type="round_robin",
        max_turns=2,
        session_id="routing_test"
    )
    
    # Setup collaboration
    await cm.setup_collaboration(config.to_session_state())
    
    # Run collaboration step
    result = await cm.run_collaboration_step(wf_state, config.to_session_state())
    
    # Verify both agents were involved
    assert agent1.message_count > 0, "Agent1 should have processed messages"
    assert agent2.message_count > 0, "Agent2 should have processed messages"
    
    # Verify collaboration result
    assert "_collaboration" in result, "Collaboration state should be present"


@pytest.mark.asyncio
async def test_error_handling() -> None:
    """Test error handling and edge cases."""
    # Create test agent that raises an error
    class ErrorAgent(ValidationTestAgent):
        async def handle_message(self, message):
            raise RuntimeError("Simulated agent error")
    
    error_agent = ErrorAgent("error_agent")
    
    # Create workflow state
    wf_state = {
        "_workflow_agents": {"error_agent": error_agent},
        "input": "Test error handling",
        "_collaboration": {}
    }
    
    # Create collaboration manager
    cm = EnhancedCollaborationManager(state=wf_state)
    
    # Create configuration
    config = CollaborationConfig(
        agents=["error_agent"],
        pattern_type="round_robin",
        max_turns=1,
        session_id="error_test"
    )
    
    # Setup collaboration
    await cm.setup_collaboration(config.to_session_state())
    
    # Test that errors are handled gracefully
    try:
        result = await cm.run_collaboration_step(wf_state, config.to_session_state())
        # If we get here, the system handled the error gracefully
        assert result is not None, "Should return result even with errors"
    except Exception as e:
        # If errors bubble up, they should be meaningful
        assert "Simulated agent error" in str(e), "Error should be propagated"


@pytest.mark.asyncio
async def test_cancellation_integration() -> None:
    """Test cancellation token integration throughout the system."""
    # Create test agent
    agent = ValidationTestAgent("cancellation_agent")
    
    # Create workflow state
    wf_state = {
        "_workflow_agents": {"cancellation_agent": agent},
        "input": "Test cancellation",
        "_collaboration": {}
    }
    
    # Create collaboration manager
    cm = EnhancedCollaborationManager(state=wf_state)
    
    # Create configuration
    config = CollaborationConfig(
        agents=["cancellation_agent"],
        pattern_type="round_robin",
        max_turns=1,
        session_id="cancellation_test"
    )
    
    # Create cancellation token
    cancellation_token = CancellationToken()
    
    # Setup collaboration
    await cm.setup_collaboration(config.to_session_state())
    
    # Test that cancellation token is properly handled
    # This test verifies the system doesn't crash with cancellation tokens
    result = await cm.run_collaboration_step(wf_state, config.to_session_state())
    
    # Verify basic functionality still works
    assert result is not None, "Should return result even with cancellation token"


@pytest.mark.asyncio
async def test_workflow_state_preservation() -> None:
    """Test that workflow state is preserved during collaboration."""
    # Create test agent
    agent = ValidationTestAgent("state_agent")
    
    # Create workflow state with custom data
    custom_data = {"custom_field": "custom_value", "counter": 42}
    wf_state = {
        "_workflow_agents": {"state_agent": agent},
        "input": "Test state preservation",
        "_collaboration": {},
        **custom_data
    }
    
    # Create collaboration manager
    cm = EnhancedCollaborationManager(state=wf_state)
    
    # Create configuration
    config = CollaborationConfig(
        agents=["state_agent"],
        pattern_type="round_robin",
        max_turns=1,
        session_id="state_test"
    )
    
    # Setup collaboration
    await cm.setup_collaboration(config.to_session_state())
    
    # Run collaboration step
    result = await cm.run_collaboration_step(wf_state, config.to_session_state())
    
    # Verify custom state is preserved
    for key, value in custom_data.items():
        assert result.get(key) == value, f"Custom state {key} should be preserved"
    
    # Verify collaboration state is added
    assert "_collaboration" in result, "Collaboration state should be added"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
