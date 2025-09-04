#!/usr/bin/env python3
"""
Streaming Manager - Dedicated token delta streaming for agents

This module provides a lightweight adapter for token-level streaming that
works alongside MessageRouter without mixing responsibilities. It implements
the delta streaming interface that RouterPump expects.
"""

import asyncio
import time
from typing import Dict, Any, List, Optional, AsyncIterator
from core.tools.logging.core.manager import get_logger


class StreamingManager:
    """
    Manages real-time token delta streaming for agents.
    
    This is a dedicated adapter that handles token-level streaming without
    mixing responsibilities with MessageRouter's complete message routing.
    """
    
    def __init__(self):
        """Initializes the delta streaming manager."""
        # Queues to hold token deltas for each agent
        self.delta_queues: Dict[str, asyncio.Queue] = {}
        self._agent_names: set[str] = set()
        # Monotonic counters per message (not per sender)
        self._message_counters: Dict[str, int] = {}
        # Optional registry of streams -> metadata
        self._streams: Dict[str, Dict[str, Any]] = {}
        
        get_logger().emit("debug", message="Initialized StreamingManager", category="streaming")

    def register_agent(self, agent_name: str) -> None:
        """
        Registers an agent to receive streamed deltas.
        
        Args:
            agent_name: Name of the agent to register
        """
        if agent_name not in self._agent_names:
            self.delta_queues[agent_name] = asyncio.Queue(maxsize=1024)  # Backpressure protection
            self._agent_names.add(agent_name)
            get_logger().emit("debug", message=f"Registered agent {agent_name} for streaming", category="streaming")

    async def unregister_agent(self, agent_name: str) -> None:
        """
        Unregisters an agent from streaming.
        
        Args:
            agent_name: Name of the agent to unregister
        """
        if agent_name in self._agent_names:
            # Clear any pending deltas
            await self.clear_deltas(agent_name)
            del self.delta_queues[agent_name]
            self._agent_names.discard(agent_name)
            get_logger().emit("debug", message=f"Unregistered agent {agent_name} from streaming", category="streaming")

    async def new_stream(
        self,
        session_id: str,
        step_id: str,
        agent_names: List[str],
        stream_id: str,
        cancel_token: Optional[Any] = None,
    ) -> str:
        """
        Register a stream for a collaboration step. Caller provides stream_id.

        Streams are implemented by tagging deltas with the stream_id (as msg_id).
        """
        self._streams[stream_id] = {
            "session_id": session_id,
            "step_id": step_id,
            "agents": list(agent_names),
            "cancel_token": cancel_token,
            "created_at": time.time(),
        }
        get_logger().emit("debug", message=
            f"Registered stream {stream_id} for session {session_id} step {step_id}",
            category="streaming",
            session_id=session_id,
            step_id=step_id,
        )
        return stream_id

    def attach_cancel_token(self, stream_id: str, cancel_token: Any) -> None:
        """Attach or override the cancellation token for a stream."""
        stream = self._streams.get(stream_id)
        if stream is None:
            self._streams[stream_id] = {"cancel_token": cancel_token, "agents": []}
        else:
            stream["cancel_token"] = cancel_token

    def get_cancel_token(self, stream_id: str) -> Optional[Any]:
        """Get the cancellation token associated with the stream, if any."""
        stream = self._streams.get(stream_id)
        if stream is None:
            return None
        return stream.get("cancel_token")

    async def publish_token(self, stream_id: str, agent_name: str, delta: str) -> bool:
        """
        Publish a token delta for a given stream. Internally tags the delta with stream_id.
        """
        return await self.broadcast_token_delta(agent_name, delta, msg_id=stream_id)

    async def complete(self, stream_id: str, agent_name: str, final_meta: Optional[Dict[str, Any]] = None) -> None:
        """
        Mark a stream as complete for a given agent by enqueueing a completion marker.
        Consumers can decide to stop once queues drain; we do not enforce termination here.
        """
        # Mark completion in stream registry
        stream = self._streams.get(stream_id)
        if stream is not None:
            done_agents = stream.setdefault("done_agents", set())
            try:
                done_agents.add(agent_name)
            except Exception:
                # If deserialized without set, coerce
                stream["done_agents"] = set(list(done_agents) + [agent_name]) if isinstance(done_agents, set) else {agent_name}

        marker = {
            "sender": agent_name,
            "delta": "",
            "msg_id": stream_id,
            "delta_index": self._message_counters.get(stream_id, 0) + 1,
            "timestamp": time.time(),
            "complete": True,
            "final_meta": final_meta or {},
        }
        if agent_name in self.delta_queues:
            try:
                self.delta_queues[agent_name].put_nowait(marker)
            except asyncio.QueueFull:
                # Best effort; ignore if full
                pass

    async def broadcast_token_delta(self, sender: str, delta: str, msg_id: Optional[str] = None) -> bool:
        """
        Puts a token delta into the queue for all registered agents except the sender.
        
        Args:
            sender: The name of the agent sending the delta
            delta: The token delta to be streamed
            msg_id: Message ID for correlation (auto-generated if None)
            
        Returns:
            bool: True if successfully queued, False if coalesced due to backpressure
        """
        if msg_id is None:
            # Require msg_id to be provided for proper correlation
            raise ValueError("msg_id must be provided for token delta broadcasting")
        
        # Initialize counter for new message
        if msg_id not in self._message_counters:
            self._message_counters[msg_id] = 0
        
        self._message_counters[msg_id] += 1
        delta_packet = {
            "sender": sender,
            "delta": delta,
            "msg_id": msg_id,
            "delta_index": self._message_counters[msg_id],
            "timestamp": time.time()
        }
        
        # Queue in sender's own delta queue (for RouterPump to pick up)
        if sender in self.delta_queues:
            q = self.delta_queues[sender]
            try:
                # Use put_nowait() to avoid deadlock, but with small queue size for back-pressure
                q.put_nowait(delta_packet)
                return True
            except asyncio.QueueFull:
                # Queue is full - try coalescing instead of blocking
                try:
                    # Get the last item to see if it's from the same message
                    last_item = q.get_nowait()
                    if last_item.get("msg_id") == msg_id:
                        # Same message - replace with truncation notice
                        truncation_packet = {
                            "sender": sender,
                            "delta": f"...[{q.qsize() + 1} more tokens truncated]",
                            "msg_id": msg_id,
                            "delta_index": last_item["delta_index"] + 1,
                            "timestamp": time.time(),
                            "truncated": True
                        }
                        q.put_nowait(truncation_packet)
                        return True
                    else:
                        # Different message - put back and drop current
                        q.put_nowait(last_item)
                except asyncio.QueueFull:
                    # Even truncation failed - drop silently
                    pass
                return False
        
        return False

    async def get_deltas(self, agent_name: str) -> List[Dict[str, Any]]:
        """
        Retrieves all available deltas for a specific agent from their queue.
        This is the method that RouterPump will poll.
        
        Args:
            agent_name: Name of the agent to get deltas for
            
        Returns:
            List of delta packets sorted by message and sequence
        """
        deltas = []
        if agent_name in self.delta_queues:
            q = self.delta_queues[agent_name]
            while not q.empty():
                deltas.append(await q.get())
            
            # Sort by msg_id, then by delta_index for proper ordering
            deltas.sort(key=lambda x: (x["msg_id"], x["delta_index"]))
        
        return deltas

    async def clear_deltas(self, agent: str) -> None:
        """
        Clears the delta queue for a specific agent or all agents.
        
        Args:
            agent: specific recipient queue to clear, or "*" for all
        """
        if agent == "*":
            for queue in self.delta_queues.values():
                while not queue.empty():
                    queue.get_nowait()
        elif agent in self.delta_queues:
            queue = self.delta_queues[agent]
            while not queue.empty():
                queue.get_nowait()

    def get_delta_queue_size(self, agent_name: str) -> int:
        """
        Get the current size of an agent's delta queue.
        
        Args:
            agent_name: Name of agent
            
        Returns:
            Number of deltas in the agent's delta queue
        """
        if agent_name in self.delta_queues:
            return self.delta_queues[agent_name].qsize()
        return 0

    def is_queue_empty(self, agent_name: str) -> bool:
        """
        Check if an agent's delta queue is empty.
        
        Args:
            agent_name: Name of agent
            
        Returns:
            True if the queue is empty, False otherwise
        """
        if agent_name in self.delta_queues:
            return self.delta_queues[agent_name].empty()
        return True

    async def clear_pending_deltas(self, agent_name: str, msg_id: Optional[str] = None) -> int:
        """
        Clear pending deltas for an agent, optionally filtered by msg_id.
        
        Args:
            agent_name: Name of agent
            msg_id: Optional message ID to filter by (if None, clears all)
            
        Returns:
            Number of deltas cleared
        """
        if agent_name not in self.delta_queues:
            return 0
        
        cleared_count = 0
        remaining_deltas = []
        
        # Drain the queue and filter out deltas to clear
        while not self.delta_queues[agent_name].empty():
            try:
                delta = self.delta_queues[agent_name].get_nowait()
                if msg_id is None or delta.get("msg_id") == msg_id:
                    cleared_count += 1
                else:
                    remaining_deltas.append(delta)
            except asyncio.QueueEmpty:
                break
        
        # Put back the deltas we want to keep
        for delta in remaining_deltas:
            self.delta_queues[agent_name].put_nowait(delta)
        
        return cleared_count

    def get_registered_agents(self) -> List[str]:
        """
        Get list of all registered agent names.
        
        Returns:
            List of registered agent names
        """
        return list(self._agent_names)

    async def subscribe(
        self,
        stream_id: str,
        agent_names: List[str],
        interval_ms: int = 50,
        cancel_token: Optional[Any] = None,
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Subscribe to a stream and yield delta dicts for the specified agent names.

        Deltas are filtered by msg_id == stream_id. Terminates when queues are empty
        and no new deltas arrive in a cycle, or when cancelled.
        """
        interval_s = max(interval_ms, 1) / 1000.0
        seen_complete: set[str] = set()
        while True:
            if cancel_token is not None and getattr(cancel_token, "is_cancelled", False):
                # Clear pending deltas for this stream to avoid leaks
                for name in agent_names:
                    await self.clear_pending_deltas(name, msg_id=stream_id)
                break

            for name in agent_names:
                deltas = await self.get_deltas(name)
                for delta in deltas:
                    # If cancelled, flush and stop immediately (no more yields)
                    if cancel_token is not None and getattr(cancel_token, "is_cancelled", False):
                        await self.clear_pending_deltas(name, msg_id=stream_id)
                        break
                    if delta.get("msg_id") != stream_id:
                        # Keep unrelated deltas for other subscribers
                        continue
                    if delta.get("complete"):
                        # Record completion but do not yield as a chunk
                        seen_complete.add(delta.get("sender", name))
                        continue
                    yield delta

            # Determine completion: if stream registry shows all agents done and queues are empty
            stream = self._streams.get(stream_id)
            reg_done = set()
            if stream is not None:
                da = stream.get("done_agents")
                if isinstance(da, set):
                    reg_done = da
                elif isinstance(da, list):
                    reg_done = set(da)
            all_done = all(a in (seen_complete | reg_done) for a in agent_names)

            if all_done:
                # wait for queues to drain to ensure no leftover deltas
                all_empty = True
                for name in agent_names:
                    if not self.is_queue_empty(name):
                        all_empty = False
                        break
                if all_empty:
                    break
            await asyncio.sleep(interval_s)
