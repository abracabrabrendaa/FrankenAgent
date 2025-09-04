#!/usr/bin/env python3
"""
AutoGen compatibility: conversation-level streaming helper.

This helper orchestrates multi-turn streaming by delegating each step to the
EnhancedCollaborationManager, subscribing to the step-scoped stream, and
yielding deltas. At the end (or on cancel), it yields a single TaskResult.
"""

from typing import Any, AsyncGenerator, Dict, Optional

from core.frameworks.autogen.comms.messages import TextMessage, BaseAgentEvent, BaseChatMessage
from core.frameworks.autogen.base.cancellation import CancellationToken
from core.frameworks.autogen.base.task import TaskResult
from core.frameworks.autogen.collaboration.constants import (
    DEFAULT_INTERVAL_MS, 
    ERROR_STREAMING_MANAGER, 
    ERROR_COLLABORATION, 
    ERROR_NO_RESPONSE,
    STATUS_COMPLETED
)


async def stream_conversation(
    cm: Any,
    config: Any,
    wf_state: Dict[str, Any],
    *,
    cancellation_token: Optional[CancellationToken] = None,
    pump_interval_ms: Optional[int] = None,
    default_interval_ms: int = DEFAULT_INTERVAL_MS,
) -> AsyncGenerator[BaseAgentEvent | BaseChatMessage | TaskResult, None]:
    """
    Stream a full conversation (up to max_turns) by executing step-by-step and
    yielding streaming deltas for each step. Emits a single TaskResult at the end
    (or a cancelled result if cancelled).
    
    Args:
        cm: EnhancedCollaborationManager instance
        config: CollaborationConfig or compatible object (with max_turns)
        wf_state: initial workflow state
        cancellation_token: optional cancellation token
        pump_interval_ms: optional subscription interval override
        default_interval_ms: fallback interval if not provided
    """
    # Ensure streaming manager exists
    sm = getattr(cm, "streaming_manager", None)
    if sm is None:
        raise RuntimeError(ERROR_STREAMING_MANAGER)

    last_result: Dict[str, Any] | None = None
    max_turns = getattr(config, "max_turns", 1) or 1
    interval_ms = pump_interval_ms or default_interval_ms

    for _ in range(max_turns):
        # Begin one collaboration step
        handle = await cm.begin_step(wf_state, config.to_session_state())

        # Attach cancellation to this stream (if provided)
        if cancellation_token is not None:
            try:
                sm.attach_cancel_token(handle.stream_id, cancellation_token)
            except Exception:
                pass

        # Stream this step's deltas
        agent_names = [handle.agent_name]
        async for delta in sm.subscribe(
            handle.stream_id,
            agent_names,
            interval_ms=interval_ms,
            cancel_token=cancellation_token,
        ):
            yield TextMessage(
                content=delta.get("delta", ""),
                source=delta.get("sender", "system"),
                metadata={
                    "is_stream_chunk": True,
                    **{k: v for k, v in delta.items() if k not in ("delta", "sender")},
                },
            )

        # Handle cancellation for the whole run
        if cancellation_token is not None and getattr(cancellation_token, "is_cancelled", False):
            try:
                handle.task.cancel()
            except Exception:
                pass
            yield TaskResult(messages=[], stop_reason="cancelled")
            return

        # Await step completion and propagate state; surface errors as TaskResult
        try:
            step_result = await handle.task
        except Exception as e:
            try:
                handle.task.cancel()
            except Exception:
                pass
            yield TaskResult(messages=[TextMessage(content=ERROR_COLLABORATION.format(str(e)), source="system")], stop_reason="error")
            return
        
        last_result = step_result if isinstance(step_result, dict) else last_result
        if isinstance(step_result, dict):
            # FIXED: Merge step result instead of replacing entire workflow state
            # This preserves user_request, input, goal, etc. across turns
            wf_state.update(step_result)

        # Early termination if manager marks completion
        status = (wf_state.get("_collaboration", {}) or {}).get("status")
        if status == STATUS_COMPLETED:
            break

    final_content = str((last_result or {}).get("response", ERROR_NO_RESPONSE))
    yield TaskResult(messages=[TextMessage(content=final_content, source="system")], stop_reason="completed")


