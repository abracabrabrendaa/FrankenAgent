#!/usr/bin/env python3
"""
Debug Test for CMRunner Cancellation Issue

This test simulates the full CMRunner pipeline to identify where
the 1024 tokens are leaking from during cancellation.
"""

import asyncio
import pytest
import os

# Set environment flag for streaming
os.environ["ENABLE_STREAMING"] = "1"

from core.frameworks.autogen.collaboration.config import CollaborationConfig
from core.frameworks.autogen.core.runner import CMRunner
from core.frameworks.autogen.collaboration.base.enhanced_collaboration_manager import EnhancedCollaborationManager
from core.frameworks.autogen.base.cancellation import CancellationToken
from core.frameworks.autogen.base.task import TaskResult
from core.frameworks.autogen.base.messages import ModelClientStreamingChunkEvent
from core.frameworks.autogen.core.response import Response
from core.frameworks.autogen.comms.messages import TextMessage


class DebugRapidStreamingAgent:
    """Debug version of RapidStreamingAgent with detailed logging."""
    
    def __init__(self, name: str):
        self.name = name
        self.is_chat_mode = True
        self.tokens_produced = 0
        self.cancellation_checks = 0
    
    async def on_messages_stream(self, messages, cancellation_token):
        print(f"🔍 [{self.name}] Starting on_messages_stream")
        print(f"🔍 [{self.name}] Cancellation token: {cancellation_token}")
        print(f"🔍 [{self.name}] Token cancelled at start: {cancellation_token.is_cancelled if cancellation_token else 'None'}")
        
        # Produce tokens with detailed logging
        for i in range(1200):
            self.tokens_produced += 1
            
            # Check cancellation every 10 tokens
            if i % 10 == 0:
                self.cancellation_checks += 1
                is_cancelled = cancellation_token and cancellation_token.is_cancelled
                print(f"🔍 [{self.name}] Token {i}: cancellation check #{self.cancellation_checks}, cancelled={is_cancelled}")
                
                if is_cancelled:
                    print(f"🔍 [{self.name}] CANCELLATION DETECTED at token {i}, breaking loop")
                    break
            
            # Add small delay to make cancellation more likely to be detected
            await asyncio.sleep(0.001)
            yield ModelClientStreamingChunkEvent(content=f"token{i}", source=self.name)
        
        print(f"🔍 [{self.name}] Finished token loop, produced {self.tokens_produced} tokens")
        
        # Final cancellation check
        if cancellation_token and cancellation_token.is_cancelled:
            print(f"🔍 [{self.name}] CANCELLATION detected before final response, returning early")
            return
        
        print(f"🔍 [{self.name}] Yielding final response")
        yield Response(chat_message=TextMessage(content="Rapid response complete", source=self.name))
    
    async def handle_message(self, message):
        from core.frameworks.autogen.collaboration.base.agent_message import AgentMessage, MessageType
        return AgentMessage(
            sender=self.name,
            message_type=MessageType.RESPONSE,
            content="Rapid response",
            session_id=message.session_id,
            turn_number=message.turn_number
        )
    
    async def run(self, inputs):
        return {"output": "Rapid response complete"}


def debug_print(*args, **kwargs):
    """Always print debug info for this test file."""
    print(*args, **kwargs)


@pytest.mark.asyncio
async def test_cmrunner_cancellation_full_pipeline():
    """Test cancellation through the full CMRunner pipeline."""
    debug_print("\n🧪 Testing Full CMRunner Pipeline Cancellation...")
    
    # Create agent
    rapid_agent = DebugRapidStreamingAgent("RapidAgent")
    
    # Setup collaboration
    config = CollaborationConfig(
        agents=["rapid_agent"],
        pattern_type="round_robin",
        max_turns=1,
        session_id="cmrunner_cancellation_test"
    )
    
    # Create workflow state with agents
    wf_state = {
        "_workflow_agents": {
            "rapid_agent": rapid_agent
        }
    }
    
    cm = EnhancedCollaborationManager(state=wf_state)
    runner = CMRunner(cm, config)
    
    # Create cancellation token
    cancellation_token = CancellationToken()
    
    # Track what happens in the full pipeline
    chunks_before_cancel = []
    chunks_after_cancel = []
    cancelled = False
    
    async def _run():
        nonlocal cancelled
        print(f"🔍 [CMRunner] Starting run_stream with cancellation_token={cancellation_token}")
        print(f"🔍 [CMRunner] Token cancelled at start: {cancellation_token.is_cancelled}")
        
        async for item in runner.run_stream(
            task="This will be cancelled",
            cancellation_token=cancellation_token
        ):
            print(f"🔍 [CMRunner] Received item: {type(item).__name__}")
            
            if hasattr(item, 'metadata') and item.metadata.get('is_stream_chunk'):
                if not cancelled:
                    chunks_before_cancel.append(item)
                    print(f"🔄 [CMRunner] Token: '{item.content}' from {item.source}")
                    # Cancel after first token
                    print(f"🛑 [CMRunner] CANCELLING after first token!")
                    cancellation_token.cancel()
                    cancelled = True
                    # Wait to see if more tokens leak through
                    await asyncio.sleep(0.2)
                else:
                    chunks_after_cancel.append(item)
                    print(f"⚠️  [CMRunner] LEAK: Token '{item.content}' after cancellation")
            elif isinstance(item, TaskResult):
                print(f"📥 [CMRunner] Final Result: {item.stop_reason}")
            else:
                print(f"📨 [CMRunner] Other item: {item}")
    
    await asyncio.wait_for(_run(), timeout=10.0)
    
    debug_print(f"📊 CMRunner Pipeline Results:")
    debug_print(f"  - Tokens before cancellation: {len(chunks_before_cancel)}")
    debug_print(f"  - Tokens after cancellation: {len(chunks_after_cancel)}")
    debug_print(f"  - Cancellation triggered: {cancelled}")
    debug_print(f"  - Agent produced: {rapid_agent.tokens_produced} tokens")
    debug_print(f"  - Agent cancellation checks: {rapid_agent.cancellation_checks}")
    
    # Check router queue size
    router = runner.router
    queue_size = router.delta_queues["rapid_agent"].qsize()
    debug_print(f"  - Router queue size: {queue_size}")
    
    # This will help us see if the issue is in the CMRunner layer
    if chunks_before_cancel:
        debug_print(f"  - First few tokens: {[c.content for c in chunks_before_cancel[:5]]}")
    
    if chunks_after_cancel:
        debug_print(f"  - First few leaked tokens: {[c.content for c in chunks_after_cancel[:5]]}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"]) 