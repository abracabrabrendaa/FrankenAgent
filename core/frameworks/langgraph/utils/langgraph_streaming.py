#!/usr/bin/env python3
"""
LangGraph Streaming Utility - Minimal streaming logic extracted from workflow executor

This utility handles the core LangGraph streaming functionality:
1. Graph execution with astream_events
2. Event processing via event_bridge
3. Final state extraction
4. HITL route auditing integration

Enhanced with thread_id passing for complete execution tracing.
"""

import asyncio
from typing import AsyncGenerator, Dict, Any, Union


async def stream_langgraph_workflow(
    graph,
    initial_state: Union[Dict[str, Any], Any],  # Accept dict, TracedState, or any other type
    config: Union[Dict[str, Any], Any],  # Accept dict or any config type
    streaming_manager=None,
    timeout: float = 300.0,
    default_agent_name: str = "langgraph_agent",
    enable_hitl_cli: bool = False
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    Stream LangGraph workflow with minimal streaming logic.
    
    Enhanced with HITL route auditing by passing thread_id to event bridge.
    
    Args:
        graph: LangGraph workflow graph
        initial_state: Initial workflow state
        config: LangGraph configuration (dict or object with configurable attribute)
        streaming_manager: Optional StreamingManager for token streaming
        timeout: Execution timeout in seconds
        default_agent_name: Fallback agent name for attribution
        
    Yields:
        Final workflow outputs from on_chain_end events
    """
    # Track timing for timeout
    stream_start = asyncio.get_event_loop().time()
    
    # Extract thread_id from config for HITL auditing
    thread_id = None
    if isinstance(config, dict) and "configurable" in config:
        thread_id = config["configurable"].get("thread_id")
    elif hasattr(config, "configurable"):
        # Use getattr to safely access the configurable attribute
        configurable = getattr(config, "configurable", None)
        if configurable is not None:
            thread_id = getattr(configurable, "thread_id", None)
    
    # Enable state tracing if requested
    import os
    enable_state_trace = os.environ.get("ENABLE_STATE_TRACE", "false").lower() == "true"
    if enable_state_trace and thread_id:
        from core.frameworks.langgraph.utils.state_trace import TracedState, TracedLangGraphState
        traced_state = TracedState(initial_state, run_id=thread_id)
        # Wrap in TracedLangGraphState for LangGraph's automatic merging
        initial_state = TracedLangGraphState(traced_state)  
    
    if enable_hitl_cli:
        # Use our new HITL system - streaming driver for token streaming
        print("🚀 Using HITL Gate System with Streaming Driver")
        
        try:
            from core.frameworks.langgraph.hitl.driver_streaming import HitlStreamDriver
            from core.frameworks.langgraph.hitl.io_cli import CliHitlIO
            
            # Create streaming HITL driver
            io = CliHitlIO()
            driver = HitlStreamDriver(graph, io, thread_id or "unknown")
            
            # Use streaming HITL system
            async for final_result in driver.run(initial_state):
                if final_result:
                    # PROOF/STREAMING: Check final result for branch keys
                    def _scan_branch_keys(data):
                        if isinstance(data, dict):
                            return [k for k in data.keys() if isinstance(k, str) and k.startswith("branch:")]
                        return []
                    
                    bad_keys = _scan_branch_keys(final_result)
                    if bad_keys:
                        import traceback
                        traceback.print_stack(limit=6)
                    
                    yield final_result
            return
        except Exception as e:
            import traceback
            traceback.print_exc()
            raise
    else:
        # Get LangGraph event stream
        events = graph.astream_events(initial_state, config=config)
        
        # Process events via event bridge (handles token streaming + HITL auditing)
        from core.frameworks.langgraph.utils.event_bridge import map_langgraph_events
        
        async for event in map_langgraph_events(
            events=events,
            streaming_manager=streaming_manager,
            default_agent_name=default_agent_name,
            thread_id=thread_id  # Pass thread_id for HITL route auditing
        ):
            # Timeout guard
            if asyncio.get_event_loop().time() - stream_start > timeout:
                raise asyncio.TimeoutError(f"Workflow execution exceeded {timeout}s timeout")
            
            # Extract final states from completion events
            if event.get("event") == "on_chain_end":
                out = (event.get("data", {}) or {}).get("output", {})
                if out:
                    yield out
