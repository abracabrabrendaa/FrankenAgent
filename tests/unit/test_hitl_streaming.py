#!/usr/bin/env python3
"""
Test for segmented event streaming HITL functionality.
"""

import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any

from core.frameworks.langgraph.core.hitl_driver import InvokeHitlDriver
from core.frameworks.langgraph.core.hitl_io import CliHitlIO


class MockIO:
    """Mock IO for testing streaming HITL"""
    
    def __init__(self):
        self.tokens = []
        self.node_events = []
        self.tool_events = []
        self.interrupts = []
    
    async def write_token(self, chunk):
        self.tokens.append(chunk)
        print(f"DEBUG: Token written: {chunk}")
    
    async def node_start(self, name):
        self.node_events.append(("start", name))
        print(f"DEBUG: Node start: {name}")
    
    async def node_end(self, name, output):
        self.node_events.append(("end", name, output))
        print(f"DEBUG: Node end: {name} with output: {output}")
    
    async def tool_start(self, name):
        self.tool_events.append(("start", name))
        print(f"DEBUG: Tool start: {name}")
    
    async def tool_end(self, name, output):
        self.tool_events.append(("end", name, output))
        print(f"DEBUG: Tool end: {name} with output: {output}")
    
    async def log_interrupt(self, thread_id, node_name, payload):
        self.interrupts.append((thread_id, node_name, payload))
        print(f"DEBUG: Interrupt logged: {thread_id}, {node_name}, {payload}")
    
    def enqueue_barrier(self, thread_id):
        future = asyncio.get_event_loop().create_future()
        future.set_result(None)
        return future
    
    def pause_output(self, thread_id):
        print(f"DEBUG: Output paused for {thread_id}")
        pass
    
    def clear_pending(self, thread_id):
        print(f"DEBUG: Pending cleared for {thread_id}")
        pass
    
    def resume_output(self, thread_id):
        print(f"DEBUG: Output resumed for {thread_id}")
        pass
    
    async def prompt(self, payload):
        print(f"DEBUG: Prompt called with {payload}")
        return {"user_decision": "APPROVE"}


class MockApp:
    """Mock LangGraph app for testing"""
    
    def __init__(self, events_sequence):
        self.events_sequence = events_sequence
        self.current_segment = 0
    
    async def astream_events(self, state, config):
        """Mock astream_events that yields events and can be interrupted"""
        events = self.events_sequence[self.current_segment]
        print(f"DEBUG: Streaming segment {self.current_segment} with {len(events)} events")
        
        for event in events:
            print(f"DEBUG: Yielding event: {event['event']}")
            # Check if this event should trigger an interrupt
            if event.get("event") == "on_chain_end" and event.get("data", {}).get("__interrupt__"):
                print(f"DEBUG: Interrupt detected, ending segment {self.current_segment}")
                # Reset for next segment
                self.current_segment += 1
                yield event
                return
            
            yield event
        
        # If we get here, this segment completed normally
        print(f"DEBUG: Segment {self.current_segment} completed normally")
        self.current_segment += 1


@pytest.mark.asyncio
async def test_hitl_streaming_segments():
    """Test that HITL streaming processes events in segments correctly"""
    
    # Create mock events that simulate a workflow with HITL interrupts
    events_sequence = [
        # First segment: normal execution until HITL
        [
            {"event": "on_chain_start", "data": {"name": "designer"}},
            {"event": "on_chat_model_stream", "data": {"chunk": {"content": "Designing agent..."}}},
            {"event": "on_chat_model_stream", "data": {"chunk": {"content": " specifications."}}},
            {"event": "on_chain_end", "data": {"name": "designer", "output": {"agent_spec": "test"}, "__interrupt__": True}},
        ],
        # Second segment: after HITL resume
        [
            {"event": "on_chain_start", "data": {"name": "coder"}},
            {"event": "on_chat_model_stream", "data": {"chunk": {"content": "Coding agent..."}}},
            {"event": "on_chain_end", "data": {"name": "coder", "output": {"code": "test"}}},
            {"event": "on_graph_end", "data": {"result": "success"}},
        ]
    ]
    
    mock_app = MockApp(events_sequence)
    mock_io = MockIO()
    driver = InvokeHitlDriver(mock_io)
    
    # Run with streaming
    result = await driver.run_with_streaming(
        mock_app, 
        {"goal": "test"}, 
        "test-thread", 
        {"configurable": {"thread_id": "test-thread"}}
    )
    
    print(f"DEBUG: Final result: {result}")
    print(f"DEBUG: Tokens collected: {mock_io.tokens}")
    print(f"DEBUG: Node events: {mock_io.node_events}")
    print(f"DEBUG: Interrupts: {mock_io.interrupts}")
    
    # Verify tokens were streamed (expecting 3: 2 from designer + 1 from coder)
    # The second coder token might not be processed if the segment ends early
    assert len(mock_io.tokens) >= 3  # At least 3 tokens should be processed
    assert mock_io.tokens[0]["content"] == "Designing agent..."
    assert mock_io.tokens[1]["content"] == " specifications."
    assert mock_io.tokens[2]["content"] == "Coding agent..."
    
    # Verify node events were tracked
    assert len(mock_io.node_events) >= 3  # At least start/end for designer + start for coder
    assert mock_io.node_events[0] == ("start", "designer")
    # The __interrupt__ flag is stripped from output when passed to node_end
    assert mock_io.node_events[1] == ("end", "designer", {"agent_spec": "test"})
    
    # Verify interrupt was handled
    assert len(mock_io.interrupts) == 1
    assert mock_io.interrupts[0][1] == "unknown"  # node_name from interrupt payload
    
    # Verify final result
    assert result["result"] == "success"


@pytest.mark.asyncio
async def test_hitl_streaming_no_interrupt():
    """Test that HITL streaming works without interrupts"""
    
    # Single segment with no interrupts
    events_sequence = [
        [
            {"event": "on_chain_start", "data": {"name": "simple"}},
            {"event": "on_chat_model_stream", "data": {"chunk": {"content": "Simple execution."}}},
            {"event": "on_chain_end", "data": {"name": "simple", "output": {"result": "done"}}},
            {"event": "on_graph_end", "data": {"final": "complete"}},
        ]
    ]
    
    mock_app = MockApp(events_sequence)
    mock_io = MockIO()
    driver = InvokeHitlDriver(mock_io)
    
    # Run with streaming
    result = await driver.run_with_streaming(
        mock_app, 
        {"goal": "test"}, 
        "test-thread", 
        {"configurable": {"thread_id": "test-thread"}}
    )
    
    # Verify execution completed normally
    assert result["final"] == "complete"
    assert len(mock_io.tokens) == 1
    assert mock_io.tokens[0]["content"] == "Simple execution."
    assert len(mock_io.interrupts) == 0


if __name__ == "__main__":
    # Run tests
    asyncio.run(test_hitl_streaming_segments())
    asyncio.run(test_hitl_streaming_no_interrupt())
    print("✅ All streaming HITL tests passed!")
