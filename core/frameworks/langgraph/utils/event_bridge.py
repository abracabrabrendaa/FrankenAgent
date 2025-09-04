#!/usr/bin/env python3
"""
Event Bridge - Maps LangGraph events to StreamingManager for token streaming

This module bridges LangGraph's event stream to the existing StreamingManager
infrastructure, enabling real-time token streaming for LangGraph workflows.
"""


from typing import Dict, Any, Optional
from core.tools.logging.core.manager import get_logger
from core.workflows.utils.ids import get_execution, stream_scope, current_stream_id


_STOP_THREADS: set[str] = set()

def mark_stop(thread_id: Optional[str]) -> None:
    if thread_id:
        _STOP_THREADS.add(thread_id)

def clear_stop(thread_id: Optional[str]) -> None:
    if thread_id and thread_id in _STOP_THREADS:
        _STOP_THREADS.remove(thread_id)

def is_stopped(thread_id: Optional[str]) -> bool:
    return bool(thread_id and thread_id in _STOP_THREADS)


def _event_agent_name(ev, default_workflow_name: str) -> str:
    """Extract node attribution from LangGraph event - prefer node name over workflow name"""
    # LangGraph events have structure: event.data.name or event.data.run_name
    data = ev.get("data", {}) or {}
    node = data.get("name") or data.get("run_name")
    if node:
        return node
    
    # Fallback to tags if available
    tags = ev.get("tags") or []
    return tags[0] if tags else default_workflow_name


def _turn_key(ev: dict) -> str:
    """Create a stable key for this LLM call turn"""
    data = ev.get("data", {}) or {}
    return data.get("run_id") or data.get("id") or f"{ev.get('event')}-{id(ev)}"


def _extract_text_delta(ev: dict) -> Optional[str]:
    """Defensive delta extraction - handles multiple provider formats"""
    d = (ev.get("data") or {}).get("delta") or {}
    
    # Common shapes
    if isinstance(d, dict) and "content" in d:
        return d["content"]
    if isinstance(d, list) and d and isinstance(d[0], dict) and "text" in d[0]:
        return d[0]["text"]
    
    # Some integrations place chunk under data.chunk
    c = (ev.get("data") or {}).get("chunk")
    if isinstance(c, dict) and "content" in c:
        return c["content"]
    
    # Handle object-like data
    if hasattr(d, 'content'):
        return getattr(d, 'content', '')
    
    return None


def _extract_usage_metadata(event_data: dict) -> dict:
    """Extract usage metadata following AutoGen pattern"""
    final_meta = event_data or {}
    
    # Extract usage if available
    usage = final_meta.get("usage", {})
    if usage:
        # Ensure usage has expected fields
        final_meta["usage"] = {
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "completion_tokens": usage.get("completion_tokens", 0),
            "total_tokens": usage.get("total_tokens", 0),
            "cost_estimate": usage.get("cost_estimate", 0.0)
        }
    
    return final_meta


async def map_langgraph_events(
    events,  # LangGraph AsyncIterator[StreamEvent] type
    streaming_manager,
    default_agent_name: str = "langgraph_agent",
    thread_id: Optional[str] = None
):
    """
    Map LangGraph events to StreamingManager calls for token streaming.
    
    Args:
        events: LangGraph event stream from astream_events()
        streaming_manager: StreamingManager instance for token broadcasting
        default_agent_name: Fallback name if node attribution unavailable
        thread_id: Thread ID for HITL auditing (optional)
        
    Yields:
        LangGraph events (with token events processed by StreamingManager)
    """

    
    # Get logger once for the entire function
    logger = get_logger()
    
    # No need to track active streams - stream_scope handles this
    
    # Initialize variables that might be referenced in exception handling
    event_type = "unknown"
    event_data = {}
    
    try:
        async for event in events:
            # If a stop was requested for this thread, drain/exit
            if is_stopped(thread_id):
                return
            # Handle both dict-like and object-like events
            event_type = getattr(event, 'event', None) or event.get("event", None) if hasattr(event, 'get') else None
            event_data = getattr(event, 'data', None) or event.get("data", {}) if hasattr(event, 'get') else {}
            
            # Extract node attribution (prefer node name over workflow name)
            agent_name = _event_agent_name(event, default_agent_name)
            
            # Process token streaming events
            if event_type == "on_chat_model_stream":
                # Extract text delta defensively
                delta_content = _extract_text_delta(event)
                
                if delta_content and streaming_manager:
                    # Use stream_scope for turn-based streaming
                    turn_key = _turn_key(event)
                    with stream_scope(f"turn:{turn_key}"):
                        stream_id = current_stream_id()
                        if stream_id:
                            # Broadcast token delta to StreamingManager
                            try:
                                await streaming_manager.broadcast_token_delta(
                                    sender=agent_name,
                                    delta=delta_content,
                                    msg_id=stream_id
                                )
                                logger.emit("info",
                                    message="Token delta broadcasted",
                                    category="langgraph_streaming",
                                    stream_id=stream_id,
                                    agent=agent_name,
                                    delta_length=len(delta_content)
                                )
                            except Exception as e:
                                logger.emit("error",
                                    message="Failed to broadcast token delta",
                                    category="langgraph_streaming",
                                    stream_id=stream_id,
                                    error=str(e)
                                )
                        
            elif event_type == "on_chat_model_end":
                # Mark stream completion with usage metadata
                if streaming_manager:
                    turn_key = _turn_key(event)
                    with stream_scope(f"turn:{turn_key}"):
                        stream_id = current_stream_id()
                        if stream_id:
                            # Extract usage metadata (following AutoGen pattern)
                            final_meta = _extract_usage_metadata(event_data)
                            
                            try:
                                await streaming_manager.complete(
                                    stream_id,
                                    agent_name=agent_name,
                                    final_meta=final_meta
                                )
                                
                                logger.emit("info",
                                    message="Stream completed",
                                    category="langgraph_streaming",
                                    stream_id=stream_id,
                                    agent=agent_name
                                )
                            except Exception as e:
                                logger.emit("error",
                                    message="Failed to complete stream",
                                    category="langgraph_streaming",
                                    stream_id=stream_id,
                                    error=str(e)
                                )
            
            # HITL-specific event handling
            elif event_type == "on_interrupt":
                logger.emit("info",
                    message="LangGraph interrupt event",
                    category="langgraph_streaming",
                    event_type=event_type,
                    agent=agent_name
                )
            
            # Yield the event for downstream processing
            yield event
            
    except Exception as e:
        logger.emit("error",
            error_message=str(e),
            error_type="event_bridge_failure",
            framework="langgraph",
            operation="event_processing",
            context=f"event_type={event_type}"
        )
        raise


def process_single_event(
    event: Any,  # LangGraph StreamEvent type
    streaming_manager,
    agent_name: str = "langgraph_agent"
) -> Any:  # Return same type as input
    """
    Process a single LangGraph event for token streaming.
    
    Args:
        event: Single LangGraph event
        streaming_manager: StreamingManager instance for token broadcasting
        agent_name: Name of the agent for token attribution
        
    Returns:
        Processed event (same event, with streaming side effects)
    """
    # Get logger once for this function
    logger = get_logger()
    
    try:
        # Process token streaming events
        if event.get("event") == "on_chat_model_stream":
            # Extract token delta from LangGraph event
            delta_data = event.get("data", {})
            delta_content = delta_data.get("delta", {}).get("content", "")
            
            if delta_content and streaming_manager:
                # Broadcast token delta to StreamingManager
                try:
                    # Use asyncio.create_task for non-blocking async call
                    import asyncio
                    asyncio.create_task(
                        streaming_manager.broadcast_token_delta(
                            sender=agent_name,
                            delta=delta_content,
                            msg_id=get_execution().execution_id
                        )
                    )
                    logger.emit("info",
                        message="Token delta broadcasted",
                        category="langgraph_streaming",
                        execution_id=get_execution().execution_id,
                        agent=agent_name,
                        delta_length=len(delta_content)
                    )
                except Exception as e:
                    logger.emit("error",
                        message="Failed to broadcast token delta",
                        category="langgraph_streaming",
                        error=str(e)
                    )
                    
        elif event.get("event") == "on_chat_model_end":
            # Mark stream completion
            if streaming_manager:
                try:
                    # Use asyncio.create_task for non-blocking async call
                    import asyncio
                    asyncio.create_task(
                        streaming_manager.complete(
                            get_execution().execution_id,
                            agent_name=agent_name,
                            final_meta=event.get("data", {})
                        )
                    )
                    logger.emit("info",
                        message="Stream completed",
                        category="langgraph_streaming",
                        execution_id=get_execution().execution_id,
                        agent=agent_name
                    )
                except Exception as e:
                    logger.emit("error",
                        message="Failed to complete stream",
                        category="langgraph_streaming",
                        error=str(e)
                    )
        
        # Return the original event
        return event
        
    except Exception as e:
        logger.emit("error",
            message="Event processing error",
            category="langgraph_streaming",
            error=str(e)
        )
        # Return event even if processing failed
        return event


def extract_final_state_from_events(events: list) -> Optional[Dict[str, Any]]:
    """
    Extract final state from LangGraph events.
    
    Args:
        events: List of LangGraph events
        
    Returns:
        Final state dict if found, None otherwise
    """
    # Look for workflow completion events
    for event in reversed(events):
        if event.get("event") == "on_chain_end":
            return event.get("data", {}).get("output", {})
        elif event.get("event") == "on_workflow_end":
            return event.get("data", {})
    
    return None
