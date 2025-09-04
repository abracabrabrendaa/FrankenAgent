"""
Streaming utilities for AutoGen compatibility.

This module provides RouterPump for streaming deltas and CMTranslator for
message conversion between CollaborationManager and AutoGen formats.
"""

import asyncio
from typing import Dict, Any, Sequence
from core.frameworks.autogen.comms.messages import BaseChatMessage
from core.frameworks.autogen.collaboration.base.streaming.streaming_manager import StreamingManager
from core.frameworks.autogen.base.types import CMResult
from core.frameworks.autogen.comms.message_converter import get_message_converter


class RouterPump:
    """Yields TextMessage deltas until told to stop."""

    def __init__(self, router: StreamingManager, agents: list[str], interval_s: float, cancellation_token=None):
        self.router = router
        self.agents = agents
        self.interval_s = interval_s
        self._stop = asyncio.Event()
        self.cancellation_token = cancellation_token

    def stop(self) -> None:
        self._stop.set()

    async def pump(self):
        while not self._stop.is_set():
            # Check for cancellation
            if self.cancellation_token and self.cancellation_token.is_cancelled:
                # Flush all pending deltas so nothing leaks after cancel
                await self.router.clear_deltas("*")
                break
                
            has_deltas = False
            for name in self.agents:
                deltas = await self.router.get_deltas(name)
                for delta in deltas:
                    has_deltas = True
                    yield get_message_converter().delta_to_text_message(delta)
            
            # If no deltas were found, check if we should stop
            if not has_deltas:
                # Check if all agent queues are empty
                all_empty = True
                for name in self.agents:
                    if not self.router.is_queue_empty(name):
                        all_empty = False
                        break
                
                if all_empty:
                    # No more deltas and all queues are empty, stop pumping
                    break
            
            await asyncio.sleep(self.interval_s)


class CMTranslator:
    """Handles conversion between CollaborationManager and AutoGen message formats."""

    def task_to_state(self, task: str | BaseChatMessage | Sequence[BaseChatMessage] | None, existing_state: Dict[str, Any] | None = None) -> Dict[str, Any]:
        """
        Convert AutoGen task format to workflow state format.
        
        This method is context-aware and preserves existing workflow state
        while adding task-specific information.
        
        Args:
            task: AutoGen task (string, message, or sequence)
            existing_state: Optional existing workflow state to preserve
            
        Returns:
            Workflow state with task information merged in
        """
        # Start with existing state if provided, otherwise create minimal base
        if existing_state:
            wf_state = existing_state.copy()
        else:
            wf_state = {
                "_collaboration": {},
                "_display": None
            }
        
        # Ensure messages list exists
        if "messages" not in wf_state:
            wf_state["messages"] = []
        
        # Convert task to messages and merge into state
        if task is None:
            # No task provided, just return existing state
            pass
        elif isinstance(task, str):
            # String task - add as user message and preserve as user_request/input
            wf_state["messages"].append({"content": task, "source": "user"})
            
            # Preserve existing user_request/input if present, otherwise set from task
            if "user_request" not in wf_state:
                wf_state["user_request"] = task
            if "input" not in wf_state:
                wf_state["input"] = task
                
        elif isinstance(task, BaseChatMessage):
            # BaseChatMessage - extract content and source
            content = task.to_text() if hasattr(task, 'to_text') else str(task)
            source = getattr(task, 'source', 'user') or 'user'
            
            wf_state["messages"].append({"content": content, "source": source})
            
            # Preserve existing user_request/input if present, otherwise set from content
            if "user_request" not in wf_state:
                wf_state["user_request"] = content
            if "input" not in wf_state:
                wf_state["input"] = content
                
        elif isinstance(task, Sequence):
            # Sequence of messages
            for msg in task:
                if isinstance(msg, BaseChatMessage):
                    content = msg.to_text() if hasattr(msg, 'to_text') else str(msg)
                    source = getattr(msg, 'source', 'user') or 'user'
                elif isinstance(msg, str):
                    content = msg
                    source = "user"
                else:
                    content = str(msg)
                    source = "unknown"
                
                wf_state["messages"].append({"content": content, "source": source})
                
                # Set user_request/input from first non-empty message if not already set
                if "user_request" not in wf_state and content.strip():
                    wf_state["user_request"] = content
                if "input" not in wf_state and content.strip():
                    wf_state["input"] = content
        else:
            # Fallback for unknown types
            content = str(task)
            wf_state["messages"].append({"content": content, "source": "unknown"})
            
            # Preserve existing user_request/input if present, otherwise set from content
            if "user_request" not in wf_state:
                wf_state["user_request"] = content
            if "input" not in wf_state:
                wf_state["input"] = content
        
        return wf_state

    def result_to_messages(
        self,
        result: CMResult,
        output_task_messages: bool = True,
        task_messages: list[BaseChatMessage] | None = None,
        streaming: bool = False,
        last_history_len: int = 0,
    ) -> tuple[list[BaseChatMessage], bool, int]:
        """Convert CollaborationManager result to AutoGen message format."""
        messages = []
        converter = get_message_converter()
        task_messages_emitted = False
        
        # Add task messages if requested (only once per stream)
        if output_task_messages and task_messages and not task_messages_emitted:
            messages.extend(task_messages)
            task_messages_emitted = True
        
        # Prefer full history when present (finalized run)
        if result.metadata.conversation_history:
            history = result.metadata.conversation_history
            start = last_history_len if streaming else 0
            for msg in history[start:]:
                # Use unified converter for consistent handling
                messages.append(converter.message_to_text_message(msg))
                last_history_len = len(history)
        else:
            # For active sessions, extract current response
            if result.last_response:
                messages.append(converter.to_text_message(
                    content=result.last_response,
                    source=result.last_agent or "collaboration_manager"
                ))
        
        return messages, task_messages_emitted, last_history_len 