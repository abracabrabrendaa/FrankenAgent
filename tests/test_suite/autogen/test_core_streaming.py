#!/usr/bin/env python3
"""
Core Streaming Tests - Essential Streaming Functionality

This test suite focuses on core streaming capabilities:
- Basic token streaming
- Cancellation handling
- Agent container streaming
- Message router functionality

No debug tests or duplicate functionality - just core streaming validation.
"""

import asyncio
import os
import pytest
from typing import Any, AsyncGenerator, Dict, List, Optional

# Set environment flag for streaming
os.environ["ENABLE_STREAMING"] = "1"

from core.frameworks.autogen.base.messages import ModelClientStreamingChunkEvent
from core.frameworks.autogen.base.cancellation import CancellationToken
from core.frameworks.autogen.base.task import TaskResult
from core.frameworks.autogen.collaboration.base.enhanced_collaboration_manager import EnhancedCollaborationManager
from core.frameworks.autogen.collaboration.config import CollaborationConfig
from core.frameworks.autogen.comms.messages import TextMessage
from core.frameworks.autogen.core.response import Response
from core.frameworks.autogen.core.runner import CMRunner


class StreamingTestAgent:
    """Test agent with streaming capabilities for testing."""
    
    def __init__(self, name: str, token_count: int = 10):
        self.name = name
        self.is_chat_mode = True
        self.token_count = token_count
        self.tokens_produced = 0
        self.cancellation_checks = 0
    
    async def on_messages_stream(self, messages, cancellation_token) -> AsyncGenerator[Any, None]:
        """Stream tokens with cancellation support."""
        for i in range(self.token_count):
            self.tokens_produced += 1
            
            # Check cancellation every few tokens
            if i % 3 == 0:
                self.cancellation_checks += 1
                if cancellation_token and cancellation_token.is_cancelled:
                    break
            
            # Small delay for realistic streaming
            await asyncio.sleep(0.001)
            yield ModelClientStreamingChunkEvent(content=f"token{i}", source=self.name)
        
        # Final cancellation check
        if cancellation_token and cancellation_token.is_cancelled:
            return
        
        yield Response(chat_message=TextMessage(content="Streaming complete", source=self.name))
    
    async def handle_message(self, message: Any) -> Any:
        from core.frameworks.autogen.collaboration.base.agent_message import AgentMessage, MessageType
        return AgentMessage(
            sender=self.name,
            message_type=MessageType.RESPONSE,
            content="Response complete",
            session_id=message.session_id,
            turn_number=message.turn_number
        )
    
    async def run(self, inputs: Dict[str, Any]) -> Dict[str, str]:
        return {"output": "Streaming response complete"}


@pytest.mark.asyncio
async def test_basic_streaming() -> None:
    """Test basic streaming functionality with CMRunner."""
    # Create agent
    agent = StreamingTestAgent("test_agent", token_count=5)
    
    # Setup collaboration
    config = CollaborationConfig(
        agents=["test_agent"],
        pattern_type="round_robin",
        max_turns=1,
        session_id="basic_streaming_test"
    )
    
    # Create workflow state
    wf_state = {
        "_workflow_agents": {"test_agent": agent}
    }
    
    cm = EnhancedCollaborationManager(state=wf_state)
    runner = CMRunner(cm, config)
    
    # Test streaming
    chunks = []
    async for item in runner.run_stream(task="Test streaming"):
        if hasattr(item, 'content') and hasattr(item, 'source'):
            chunks.append(item)
        elif isinstance(item, TaskResult):
            break
    
    # Verify streaming worked
    assert len(chunks) > 0, "Should have received streaming chunks"
    assert all(hasattr(chunk, 'content') for chunk in chunks), "All chunks should have content"
    assert agent.tokens_produced > 0, "Agent should have produced tokens"


@pytest.mark.asyncio
async def test_streaming_cancellation() -> None:
    """Test that streaming stops immediately on cancellation."""
    # Create agent with more tokens
    agent = StreamingTestAgent("cancel_agent", token_count=20)
    
    # Setup collaboration
    config = CollaborationConfig(
        agents=["cancel_agent"],
        pattern_type="round_robin",
        max_turns=1,
        session_id="cancellation_test"
    )
    
    wf_state = {
        "_workflow_agents": {"cancel_agent": agent}
    }
    
    cm = EnhancedCollaborationManager(state=wf_state)
    runner = CMRunner(cm, config)
    
    # Create cancellation token
    cancellation_token = CancellationToken()
    
    # Track chunks before and after cancellation
    chunks_before_cancel = []
    chunks_after_cancel = []
    cancelled = False
    
    async for item in runner.run_stream(
        task="Test cancellation",
        cancellation_token=cancellation_token
    ):
        if hasattr(item, 'content') and hasattr(item, 'source'):
            if not cancelled:
                chunks_before_cancel.append(item)
                # Cancel after first few tokens
                if len(chunks_before_cancel) >= 3:
                    cancellation_token.cancel()
                    cancelled = True
                    # Wait to see if more tokens leak through
                    await asyncio.sleep(0.1)
            else:
                chunks_after_cancel.append(item)
        elif isinstance(item, TaskResult):
            break
    
    # Verify cancellation worked
    assert len(chunks_before_cancel) >= 3, "Should have received some tokens before cancellation"
    assert len(chunks_after_cancel) <= 2, "Should have minimal tokens after cancellation (allowing for timing)"
    assert cancelled, "Cancellation should have been triggered"


@pytest.mark.asyncio
async def test_multi_agent_streaming() -> None:
    """Test streaming with multiple agents in round-robin."""
    # Create multiple agents
    agent1 = StreamingTestAgent("agent1", token_count=5)
    agent2 = StreamingTestAgent("agent2", token_count=5)
    
    # Setup collaboration
    config = CollaborationConfig(
        agents=["agent1", "agent2"],
        pattern_type="round_robin",
        max_turns=2,
        session_id="multi_agent_test"
    )
    
    wf_state = {
        "_workflow_agents": {
            "agent1": agent1,
            "agent2": agent2
        }
    }
    
    cm = EnhancedCollaborationManager(state=wf_state)
    runner = CMRunner(cm, config)
    
    # Test streaming
    chunks = []
    async for item in runner.run_stream(task="Multi-agent test"):
        if hasattr(item, 'content') and hasattr(item, 'source'):
            chunks.append(item)
        elif isinstance(item, TaskResult):
            break
    
    # Verify both agents participated
    assert len(chunks) > 0, "Should have received streaming chunks"
    sources = [chunk.source for chunk in chunks if hasattr(chunk, 'source')]
    assert "agent1" in sources, "Agent1 should have contributed"
    assert "agent2" in sources, "Agent2 should have contributed"


@pytest.mark.asyncio
async def test_streaming_agent_container() -> None:
    """Test streaming through agent container system."""
    from core.frameworks.autogen.collaboration.base.streaming.agent_container import AgentContainer
    from core.frameworks.autogen.collaboration.base.streaming.message_router import MessageRouter
    
    # Create router and container
    router = MessageRouter("test_team")
    router.register_agent("test_agent")
    
    agent = StreamingTestAgent("test_agent", token_count=8)
    container = AgentContainer(agent, "test_agent", "test_agent")
    
    # Create workflow state
    wf_state = {"input": "test goal", "_collaboration": {}}
    goal = "Test streaming"
    
    # Create cancellation token
    cancellation_token = CancellationToken()
    
    # Start the turn
    turn_task = asyncio.create_task(
        container.handle_turn(wf_state, goal, cancellation_token)
    )
    
    # Wait for completion
    result = await asyncio.wait_for(turn_task, timeout=5.0)
    
    # Verify result
    assert result is not None, "Should have received result"
    assert agent.tokens_produced > 0, "Agent should have produced tokens"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
