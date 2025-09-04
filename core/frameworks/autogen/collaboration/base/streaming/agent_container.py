#!/usr/bin/env python3
"""
Agent Container - Container for agents in collaboration teams

This module implements an agent container system similar to AutoGen's ChatAgentContainer,
providing message buffering, agent delegation, and response publishing for team participation.
"""

import asyncio
from typing import Dict, Any, List, Optional, Callable, Awaitable, Protocol
from dataclasses import dataclass, field
from core.frameworks.autogen.collaboration.base.agent_message import AgentMessage, MessageType
from core.tools.logging.utils.debug import debug
from core.tools.logging.core.manager import get_logger


@dataclass
class AgentResponse:
    """Represents a response from an agent"""
    agent_name: str
    message: AgentMessage
    timestamp: float = field(default_factory=lambda: asyncio.get_event_loop().time())
    metadata: Dict[str, Any] = field(default_factory=dict)


class AgentInterface(Protocol):
    """Minimal interface that all agents must implement"""
    
    async def handle_message(self, message: AgentMessage) -> AgentMessage:
        """Process a message and return a response"""
        ...
    
    async def reset(self, cancellation_token: Any) -> None:
        """Reset the agent's state"""
        ...


class AgentContainer:
    """
    Agent Container - Wraps agents for team participation.
    
    This implementation provides the containerization that AutoGen uses,
    adapted for our lean architecture and AgentMessage system.
    """
    
    def __init__(self, agent: Any, topic: str, agent_name: str, streaming_manager=None, max_buffer_size: int = 100):
        """
        Initialize agent container.
        
        Args:
            agent: The agent instance to wrap
            topic: The agent's topic for message routing
            agent_name: Name of the agent
            streaming_manager: Optional StreamingManager for token delta streaming
            max_buffer_size: Maximum number of messages to buffer before dropping oldest
        """
        self.agent = agent
        self.topic = topic
        self.agent_name = agent_name
        self.max_buffer_size = max_buffer_size
        self.logger = get_logger()
        
        # Message buffering (AutoGen-style)
        self.message_buffer: List[AgentMessage] = []
        self.response_buffer: List[AgentResponse] = []
        
        # Container state
        self._active = False
        self._processing = False
        self._session_id: Optional[str] = None
        
        # Response callback (set by collaboration manager)
        self.response_callback: Optional[Callable[[AgentResponse], Awaitable[None]]] = None
        
        # Error handling
        self.error_count = 0
        self.max_errors = 3
        
        # Metrics
        self.messages_received = 0
        self.messages_processed = 0
        self.messages_dropped = 0
        self.last_activity = asyncio.get_event_loop().time()
        
        # Streaming capability detection with env disable toggle
        import os as _os
        self._streaming_enabled = (
            hasattr(self.agent, "on_messages_stream")
            and _os.getenv("DISABLE_STREAMING", "false").lower() != "true"
        )
        
        # Streaming manager for token delta broadcasting
        self.streaming_manager = streaming_manager
        # Current step stream context (set by manager per request)
        # Note: stream_id is now provided by caller via request_response
        # Current cancellation context (set by manager per request)
        self._current_cancellation_token: Optional[Any] = None

        debug.log(f"Initialized AgentContainer for {agent_name} with topic {topic}", category="container")
    
    async def handle_message(self, message: AgentMessage, stream_id: Optional[str] = None) -> None:
        """
        Handle incoming message for the agent.
        
        Args:
            message: Incoming message to handle
            stream_id: Streaming correlation id for this request
        """
        try:
            self.messages_received += 1
            self.last_activity = asyncio.get_event_loop().time()
            
            debug.log(f"Agent {self.agent_name} received message from {message.sender}", 
                     category="container", agent=self.agent_name, sender=message.sender)
            
            # Buffer the message (AutoGen-style)
            self._buffer_message(message)
            
            # Process the message if container is active
            if self._active:
                await self._process_single_message(message, stream_id=stream_id)
            else:
                debug.log(f"Agent {self.agent_name} container not active, buffering message", 
                         category="container", agent=self.agent_name)
                
        except Exception as e:
            self.error_count += 1
            debug.log(f"Error handling message for {self.agent_name}: {e}", 
                     category="container", agent=self.agent_name, error=str(e))
            
            if self.error_count >= self.max_errors:
                debug.log(f"Agent {self.agent_name} exceeded max errors, deactivating", 
                         category="container", agent=self.agent_name)
                self._active = False
    
    def _buffer_message(self, message: AgentMessage) -> None:
        """
        Buffer a message for later processing.
        
        Args:
            message: Message to buffer
        """
        # Check buffer limits
        if len(self.message_buffer) >= self.max_buffer_size:
            dropped = self.message_buffer.pop(0)  # Drop oldest
            self.messages_dropped += 1
            debug.log(f"Dropped oldest message for {self.agent_name} due to buffer limit", 
                     category="container", agent=self.agent_name, dropped_sender=dropped.sender)
        
        self.message_buffer.append(message)
        debug.log(f"Buffered message for {self.agent_name}, buffer size: {len(self.message_buffer)}", 
                 category="container", agent=self.agent_name, buffer_size=len(self.message_buffer))
    
    async def drain_inbox(self) -> List[AgentMessage]:
        """
        Drain the message buffer and return all messages.
        
        Returns:
            List of all buffered messages
        """
        messages = self.message_buffer.copy()
        self.message_buffer.clear()
        debug.log(f"Drained {len(messages)} messages from {self.agent_name} inbox", 
                 category="container", agent=self.agent_name, message_count=len(messages))
        return messages
    
    async def process_all_buffered_messages(self) -> None:
        """Process all buffered messages (full history approach)."""
        if self._processing or not self.message_buffer:
            return
        
        self._processing = True
        try:
            # Process all buffered messages
            messages_to_process = self.message_buffer.copy()
            self.message_buffer.clear()
            
            debug.log(f"Processing {len(messages_to_process)} buffered messages for {self.agent_name}", 
                     category="container", agent=self.agent_name, message_count=len(messages_to_process))
            
            # Process each message individually
            for message in messages_to_process:
                await self._process_single_message(message, stream_id=None)
                
        finally:
            self._processing = False
    
    async def _process_buffered_messages(self) -> None:
        """Process buffered messages (latest-only approach)."""
        if self._processing or not self.message_buffer:
            return
        
        self._processing = True
        try:
            # Process all buffered messages
            messages_to_process = self.message_buffer.copy()
            self.message_buffer.clear()
            
            debug.log(f"Processing {len(messages_to_process)} buffered messages for {self.agent_name}", 
                     category="container", agent=self.agent_name, message_count=len(messages_to_process))
            
            # Get the most recent message (AutoGen-style approach)
            if messages_to_process:
                latest_message = messages_to_process[-1]
                await self._process_single_message(latest_message, stream_id=None)
                
        finally:
            self._processing = False
    
    async def _process_single_message(self, message: AgentMessage, stream_id: Optional[str] = None) -> None:
        """
        Process a single message through the agent.
        
        Args:
            message: Message to process
            stream_id: Streaming correlation id for this request
        """
        try:
            self.messages_processed += 1
            
            # Preview streaming fork (UX fallback) only when streaming is enabled and agent lacks native streaming
            if (
                self._streaming_enabled
                and stream_id
                and self.streaming_manager
                and not hasattr(self.agent, 'on_messages_stream')
            ):
                from core.tools.core.streaming_router import stream_model_events_with_telemetry
                agent_name = self.agent_name
                overrides = getattr(self.agent, 'config', {})

                async def _preview_stream():
                    mgr = self.streaming_manager
                    current_stream_id = stream_id  # Capture stream_id in closure
                    print(f"🔍 AGENT_CONTAINER: Preview stream calling with session_id={self._session_id!r}")
                    async for ev in stream_model_events_with_telemetry(
                        agent_name=agent_name, 
                        task=message.content, 
                        overrides=overrides,
                        session_id=self._session_id  # NEW: Pass session_id
                    ):
                        text = getattr(ev, 'content', None)
                        if isinstance(text, str) and text and mgr:
                            if hasattr(mgr, 'publish_token'):
                                await mgr.publish_token(current_stream_id, agent_name, text)
                            elif hasattr(mgr, 'broadcast_token_delta'):
                                await mgr.broadcast_token_delta(agent_name, text, current_stream_id)
                # fire and forget
                try:
                    import asyncio as _asyncio
                    _asyncio.create_task(_preview_stream())
                except Exception:
                    pass

            # Removed legacy chat-mode toggle; v2 agents assemble chat ctx in handle_message

            response_message: Optional[AgentMessage] = None

            # Optional streaming path with safe fallback
            if self._streaming_enabled:
                response_message = await self._process_with_streaming(message, stream_id=stream_id)
            
            # Fallback to non-streaming if streaming not enabled or did not yield a final message
            # Skip fallback if cancellation was requested to honor cancel semantics
            cancelled = bool(self._current_cancellation_token and getattr(self._current_cancellation_token, 'is_cancelled', False))
            if response_message is None and not cancelled and hasattr(self.agent, 'handle_message'):
                response_message = await self._process_without_streaming(message)

            if response_message is not None:
                # Create agent response
                response = AgentResponse(
                    agent_name=self.agent_name,
                    message=response_message,
                    metadata={
                        "original_sender": message.sender,
                        "session_id": self._session_id,
                        "topic": self.topic
                    }
                )

                # Buffer the response
                self.response_buffer.append(response)

                # Call response callback if set
                if self.response_callback:
                    await self.response_callback(response)

                debug.log(f"Agent {self.agent_name} processed message, response buffered", 
                         category="container", agent=self.agent_name)
            else:
                debug.log(f"Agent {self.agent_name} has no handle_message method", category="container", agent=self.agent_name)
                
        except Exception as e:
            self.error_count += 1
            debug.log(f"Error processing message for {self.agent_name}: {e}", 
                     category="container", agent=self.agent_name, error=str(e))
            
            # Create error response and ensure it surfaces promptly
            error_response = AgentMessage(
                sender=self.agent_name,
                message_type=MessageType.SYSTEM,
                content=f"Error processing message: {str(e)}",
                session_id=self._session_id or "unknown"
            )

            response = AgentResponse(
                agent_name=self.agent_name,
                message=error_response,
                metadata={"error": str(e), "topic": self.topic}
            )

            self.response_buffer.append(response)

            # Fail fast: publish stream completion so subscribers do not hang
            try:
                if self.streaming_manager and stream_id:
                    await self.streaming_manager.complete(stream_id, self.agent_name, {"error": str(e)})
            except Exception:
                pass

            if self.response_callback:
                try:
                    await self.response_callback(response)
                except Exception:
                    pass
            return
    
    async def _process_with_streaming(self, message: AgentMessage, stream_id: Optional[str] = None) -> Optional[AgentMessage]:
        """Process message using agent streaming if available. Returns final AgentMessage or None."""
        try:
            if not hasattr(self.agent, 'on_messages_stream'):
                return None

            # Import lazily to avoid heavy deps at import time
            from core.frameworks.autogen.comms.messages import TextMessage
            from core.frameworks.autogen.collaboration.base.streaming.streaming_utils import process_agent_stream

            # stream_id is passed from handle_message parameter
            input_messages = [TextMessage(content=message.content, source=message.sender)]
            terminal_or_final = await process_agent_stream(
                agent=self.agent,
                input_messages=input_messages,
                stream_id=stream_id,
                streaming_manager=self.streaming_manager,
                agent_name=self.agent_name,
                session_id=message.session_id,
                turn_number=message.turn_number,
            )
            # If terminal SYSTEM error produced, surface immediately (no fallback)
            if terminal_or_final is not None and terminal_or_final.message_type == MessageType.SYSTEM:
                return terminal_or_final
            return terminal_or_final
        except Exception as e:
            debug.log(f"Streaming failed for {self.agent_name}: {e}", category="container", agent=self.agent_name, error=str(e))
            return None

    async def _process_without_streaming(self, message: AgentMessage) -> Optional[AgentMessage]:
        """Process message without streaming using handle_message."""
        if hasattr(self.agent, 'handle_message'):
            return await self.agent.handle_message(message)
        return None

    def activate(self, session_id: Optional[str] = None) -> None:
        """
        Activate the agent container.
        
        Args:
            session_id: Session ID for the collaboration
        """
        self._active = True
        if session_id:
            self._session_id = session_id
        self.error_count = 0  # Reset error count on activation
        
        debug.log(f"Activated agent container for {self.agent_name}", 
                 category="container", agent=self.agent_name, session_id=self._session_id)
    
    def deactivate(self) -> None:
        """Deactivate the agent container."""
        self._active = False
        debug.log(f"Deactivated agent container for {self.agent_name}", 
                 category="container", agent=self.agent_name)
    
    def set_session(self, session_id: str) -> None:
        """
        Set or update the session ID.
        
        Args:
            session_id: New session ID
        """
        self._session_id = session_id
        debug.log(f"Updated session ID for {self.agent_name} to {session_id}", 
                 category="container", agent=self.agent_name, session_id=session_id)
    
    def set_response_callback(self, callback: Callable[[AgentResponse], Awaitable[None]]) -> None:
        """
        Set the response callback for publishing responses.
        
        Args:
            callback: Async function to call when agent responds
        """
        self.response_callback = callback
        debug.log(f"Set response callback for {self.agent_name}", category="container", agent=self.agent_name)
    
    async def request_response(self, content: str, sender: str = "system", stream_id: Optional[str] = None) -> None:
        """
        Request a response from the agent.
        
        Args:
            content: Content to send to the agent
            sender: Sender of the request
            stream_id: Streaming correlation id for this request (required)
        """
        if not stream_id:
            raise ValueError("stream_id is required for request_response")
            
        message = AgentMessage(
            sender=sender,
            message_type=MessageType.QUERY,
            content=content,
            session_id=self._session_id or "unknown"
        )
        
        await self.handle_message(message, stream_id=stream_id)
    
    def get_buffered_responses(self) -> List[AgentResponse]:
        """
        Get all buffered responses and clear the buffer.
        
        Returns:
            List of buffered responses
        """
        responses = self.response_buffer.copy()
        self.response_buffer.clear()
        return responses
    
    def clear_message_buffer(self) -> None:
        """Clear the message buffer."""
        self.message_buffer.clear()
        debug.log(f"Cleared message buffer for {self.agent_name}", category="container", agent=self.agent_name)
    
    def reset(self) -> None:
        """Reset the agent container state."""
        self.message_buffer.clear()
        self.response_buffer.clear()
        self.error_count = 0
        self._processing = False
        
        # Reset agent if it has a reset method
        if hasattr(self.agent, 'on_reset'):
            try:
                # Create a simple cancellation token
                class SimpleCancellationToken:
                    def __init__(self):
                        self.cancelled = False
                
                asyncio.create_task(self.agent.on_reset(SimpleCancellationToken()))
            except Exception as e:
                debug.log(f"Error resetting agent {self.agent_name}: {e}", 
                         category="container", agent=self.agent_name, error=str(e))
        
        debug.log(f"Reset agent container for {self.agent_name}", category="container", agent=self.agent_name)
    
    def get_status(self) -> Dict[str, Any]:
        """Get the status of the agent container."""
        return {
            "agent_name": self.agent_name,
            "topic": self.topic,
            "active": self._active,
            "processing": self._processing,
            "session_id": self._session_id,
            "message_buffer_size": len(self.message_buffer),
            "response_buffer_size": len(self.response_buffer),
            "error_count": self.error_count,
            "max_errors": self.max_errors,
            "max_buffer_size": self.max_buffer_size,
            "messages_received": self.messages_received,
            "messages_processed": self.messages_processed,
            "messages_dropped": self.messages_dropped,
            "last_activity": self.last_activity
        }
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for the agent container."""
        current_time = asyncio.get_event_loop().time()
        return {
            "agent_name": self.agent_name,
            "topic": self.topic,
            "buffer_utilization": len(self.message_buffer) / self.max_buffer_size if self.max_buffer_size > 0 else 0,
            "error_rate": self.error_count / max(self.messages_processed, 1),
            "drop_rate": self.messages_dropped / max(self.messages_received, 1),
            "time_since_last_activity": current_time - self.last_activity,
            "messages_received": self.messages_received,
            "messages_processed": self.messages_processed,
            "messages_dropped": self.messages_dropped
        }
    
    async def handle_turn(self, wf_state: Dict[str, Any], goal: str, 
                         cancellation_token: Optional[Any] = None) -> Any:
        """
        Workflow integration method for compatibility.
        
        Args:
            wf_state: Workflow state dictionary
            goal: Goal or query for the agent
            cancellation_token: Optional cancellation token
            
        Returns:
            Agent response content
        """
        # Create AgentMessage from workflow state
        message = AgentMessage(
            sender="system",
            message_type=MessageType.QUERY,
            content=goal,
            context={"workflow_state": wf_state},
            session_id=wf_state.get("_collaboration", {}).get("session_id", "default"),
            turn_number=wf_state.get("_collaboration", {}).get("turn_number", 0)
        )
        
        # Process message
        await self._process_single_message(message, stream_id=None)
        
        # Get response from buffer
        responses = self.get_buffered_responses()
        if responses:
            return responses[-1].message.content
        else:
            return "No response received"
    
    def __str__(self) -> str:
        return f"AgentContainer(agent={self.agent_name}, topic={self.topic}, active={self._active})" 