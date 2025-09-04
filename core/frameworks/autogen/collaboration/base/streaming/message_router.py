#!/usr/bin/env python3
"""
Message Router - Topic-based message routing for multi-agent collaboration

This module implements a message routing system similar to AutoGen's topic-based
routing, enabling true multi-agent communication with message queuing and delivery.
"""

import asyncio

from typing import Dict, Any, List, Optional, Callable, Awaitable
from dataclasses import dataclass, field
from core.frameworks.autogen.collaboration.base.agent_message import AgentMessage, MessageType
from core.tools.logging.core.manager import get_logger


@dataclass
class MessageDelivery:
    """Represents a message delivery to a specific topic"""
    message: AgentMessage
    topic: str
    timestamp: float = field(default_factory=lambda: asyncio.get_event_loop().time())
    delivered: bool = False
    error: Optional[str] = None


class MessageRouter:
    """
    Message Router - Provides topic-based message routing for multi-agent collaboration.
    
    This implementation provides the core message routing infrastructure that
    AutoGen uses, adapted for our lean architecture and AgentMessage system.
    """
    
    def __init__(self, team_id: str):
        """
        Initialize message router with team ID.
        
        Args:
            team_id: Unique identifier for the collaboration team
        """
        self.team_id = team_id
        self.logger = get_logger()
        
        # Topic definitions (AutoGen-style)
        self.group_topic = f"group_topic_{self.team_id}"
        self.agent_topics: Dict[str, str] = {}
        self.manager_topic = f"manager_topic_{self.team_id}"
        
        # Message queues
        self.group_queue: asyncio.Queue[MessageDelivery] = asyncio.Queue()
        self.agent_queues: Dict[str, asyncio.Queue[MessageDelivery]] = {}
        self.manager_queue: asyncio.Queue[MessageDelivery] = asyncio.Queue()
        
        # Unified handlers by topic (combines subscriptions and handlers)
        self.handlers_by_topic: Dict[str, Callable[[AgentMessage], Awaitable[None]]] = {}
        
        # Agent inboxes for pull-style access (round-robin coordination)
        self.agent_inboxes: Dict[str, List[AgentMessage]] = {}
        
        # Router state
        self._running = False
        self._delivery_task: Optional[asyncio.Task] = None
        
        get_logger().emit("debug", message=f"Initialized MessageRouter for team {team_id}", category="router")
    
    def register_agent(self, agent_name: str) -> str:
        """
        Register an agent and create its topic.
        
        Args:
            agent_name: Name of the agent to register
            
        Returns:
            str: The agent's topic name
        """
        if agent_name in self.agent_topics:
            return self.agent_topics[agent_name]
        
        # Create agent topic (AutoGen-style)
        agent_topic = f"{agent_name}_{self.team_id}"
        self.agent_topics[agent_name] = agent_topic
        self.agent_queues[agent_name] = asyncio.Queue()
        self.agent_inboxes[agent_name] = []
        
        get_logger().emit("debug", message=f"Registered agent {agent_name} with topic {agent_topic}", category="router")
        return agent_topic
    
    def subscribe_to_group(self, agent_name: str, handler: Callable[[AgentMessage], Awaitable[None]]) -> None:
        """
        Subscribe an agent to group messages with a handler.
        
        Args:
            agent_name: Name of the agent to subscribe
            handler: Async function to handle group messages
        """
        self.handlers_by_topic[self.group_topic] = handler
        get_logger().emit("debug", message=f"Agent {agent_name} subscribed to group topic with handler", category="router")
    
    def subscribe_to_agent(self, subscriber_name: str, agent_name: str, handler: Callable[[AgentMessage], Awaitable[None]]) -> None:
        """
        Subscribe an agent to another agent's messages with a handler.
        
        Args:
            subscriber_name: Name of the subscribing agent
            agent_name: Name of the agent to subscribe to
            handler: Async function to handle messages from the target agent
        """
        agent_topic = self.agent_topics.get(agent_name)
        if agent_topic:
            self.handlers_by_topic[agent_topic] = handler
            get_logger().emit("debug", message=f"Agent {subscriber_name} subscribed to {agent_name}'s topic with handler", category="router")
    
    def subscribe_to_manager(self, agent_name: str, handler: Callable[[AgentMessage], Awaitable[None]]) -> None:
        """
        Subscribe an agent to manager messages with a handler.
        
        Args:
            agent_name: Name of the agent to subscribe
            handler: Async function to handle manager messages
        """
        self.handlers_by_topic[self.manager_topic] = handler
        get_logger().emit("debug", message=f"Agent {agent_name} subscribed to manager topic with handler", category="router")
    
    async def broadcast_message(self, message: AgentMessage) -> None:
        """
        Broadcast a message to all group subscribers.
        
        Args:
            message: Message to broadcast
        """
        delivery = MessageDelivery(message=message, topic=self.group_topic)
        await self.group_queue.put(delivery)
        
        get_logger().emit("debug", message=f"Broadcast message from {message.sender}", category="router", sender=message.sender)
    
    async def send_to_agent(self, agent_name: str, message: AgentMessage) -> None:
        """
        Send a message to a specific agent.
        
        Args:
            agent_name: Name of the target agent
            message: Message to send
        """
        if agent_name not in self.agent_topics:
            raise ValueError(f"Agent {agent_name} not registered")
        
        delivery = MessageDelivery(message=message, topic=self.agent_topics[agent_name])
        await self.agent_queues[agent_name].put(delivery)
        
        get_logger().emit("debug", message=f"Sent message to agent {agent_name}", category="router", 
                 sender=message.sender, target=agent_name)
    
    async def send_to_manager(self, message: AgentMessage) -> None:
        """
        Send a message to the collaboration manager.
        
        Args:
            message: Message to send
        """
        delivery = MessageDelivery(message=message, topic=self.manager_topic)
        await self.manager_queue.put(delivery)
        
        get_logger().emit("debug", message=f"Sent message to manager from {message.sender}", category="router", sender=message.sender)
    
    async def receive_all(self, agent_name: str) -> List[AgentMessage]:
        """
        Pull-style API: Get all pending messages for an agent (for round-robin coordination).
        
        Args:
            agent_name: Name of the agent to get messages for
            
        Returns:
            List[AgentMessage]: All pending messages for the agent
        """
        if agent_name not in self.agent_inboxes:
            return []
        
        # Return all messages and clear the inbox
        messages = self.agent_inboxes[agent_name].copy()
        self.agent_inboxes[agent_name].clear()
        
        get_logger().emit("debug", message=f"Retrieved {len(messages)} messages for agent {agent_name}", 
                 category="router", agent=agent_name, message_count=len(messages))
        
        return messages
    
    async def receive_group_messages(self, agent_name: str) -> List[AgentMessage]:
        """
        Get all pending group messages for an agent.
        
        Args:
            agent_name: Name of the agent to get group messages for
            
        Returns:
            List[AgentMessage]: All pending group messages
        """
        messages = []
        try:
            while not self.group_queue.empty():
                delivery = self.group_queue.get_nowait()
                messages.append(delivery.message)
                delivery.delivered = True
        except asyncio.QueueEmpty:
            pass
        
        get_logger().emit("debug", message=f"Retrieved {len(messages)} group messages for agent {agent_name}", 
                 category="router", agent=agent_name, message_count=len(messages))
        
        return messages
    
    def register_message_handler(self, topic: str, handler: Callable[[AgentMessage], Awaitable[None]]) -> None:
        """
        Register a message handler for a topic.
        
        Args:
            topic: Topic to handle messages for
            handler: Async function to handle messages
        """
        self.handlers_by_topic[topic] = handler
        get_logger().emit("debug", message=f"Registered message handler for topic {topic}", category="router")
    
    async def start(self) -> None:
        """Start the message router."""
        if self._running:
            return
        
        self._running = True
        self._delivery_task = asyncio.create_task(self._delivery_loop())
        get_logger().emit("debug", message="Message router started", category="router")
    
    async def stop(self) -> None:
        """Stop the message router."""
        if not self._running:
            return
        
        self._running = False
        if self._delivery_task:
            self._delivery_task.cancel()
            try:
                await self._delivery_task
            except asyncio.CancelledError:
                pass
        
        get_logger().emit("debug", message="Message router stopped", category="router")
    
    async def _delivery_loop(self) -> None:
        """Main delivery loop for processing messages."""
        while self._running:
            try:
                # Process group messages
                await self._process_group_messages()
                
                # Process agent messages
                await self._process_agent_messages()
                
                # Process manager messages
                await self._process_manager_messages()
                
                # Small delay to prevent busy waiting
                await asyncio.sleep(0.01)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                get_logger().emit("debug", message=f"Error in delivery loop: {e}", category="router", error=str(e))
                await asyncio.sleep(0.1)  # Back off on error
    
    async def _process_group_messages(self) -> None:
        """Process messages from the group queue."""
        try:
            while not self.group_queue.empty():
                delivery = self.group_queue.get_nowait()
                
                # Add to all agent inboxes for pull-style access
                for agent_name in self.agent_inboxes:
                    self.agent_inboxes[agent_name].append(delivery.message)
                
                # Also deliver immediately if handler exists
                if self.group_topic in self.handlers_by_topic:
                    await self._deliver_with_error_handling(self.group_topic, delivery.message)
                
                delivery.delivered = True
                
        except asyncio.QueueEmpty:
            pass
    
    async def _process_agent_messages(self) -> None:
        """Process messages from agent queues."""
        for agent_name, queue in self.agent_queues.items():
            try:
                while not queue.empty():
                    delivery = queue.get_nowait()
                    
                    # Add to target agent's inbox
                    if agent_name in self.agent_inboxes:
                        self.agent_inboxes[agent_name].append(delivery.message)
                    
                    # Deliver immediately if handler exists
                    agent_topic = self.agent_topics.get(agent_name)
                    if agent_topic and agent_topic in self.handlers_by_topic:
                        await self._deliver_with_error_handling(agent_topic, delivery.message)
                    
                    delivery.delivered = True
                    
            except asyncio.QueueEmpty:
                pass
    
    async def _process_manager_messages(self) -> None:
        """Process messages from the manager queue."""
        try:
            while not self.manager_queue.empty():
                delivery = self.manager_queue.get_nowait()
                
                # Add to all agent inboxes
                for agent_name in self.agent_inboxes:
                    self.agent_inboxes[agent_name].append(delivery.message)
                
                # Also deliver immediately if handler exists
                if self.manager_topic in self.handlers_by_topic:
                    await self._deliver_with_error_handling(self.manager_topic, delivery.message)
                
                delivery.delivered = True
                
        except asyncio.QueueEmpty:
            pass
    
    async def _deliver_with_error_handling(self, topic: str, message: AgentMessage) -> None:
        """
        Deliver a message to a topic with error handling and escalation.
        
        Args:
            topic: Topic to deliver to
            message: Message to deliver
        """
        try:
            handler = self.handlers_by_topic[topic]
            await handler(message)
            
        except Exception as e:
            get_logger().emit("debug", message=f"Error delivering message to topic {topic}: {e}", category="router", 
                     topic=topic, error=str(e))
            
            # Escalate error to manager
            error_message = AgentMessage(
                sender="MessageRouter",
                content=f"Delivery error in topic {topic}: {str(e)}",
                message_type=MessageType.SYSTEM,
                metadata={"original_message": message.to_dict(), "error": str(e)}
            )
            
            try:
                await self.send_to_manager(error_message)
            except Exception as escalation_error:
                get_logger().emit("debug", message=f"Failed to escalate error to manager: {escalation_error}", 
                         category="router", error=str(escalation_error))
    
    def get_topic_info(self) -> Dict[str, Any]:
        """Get information about topics and handlers."""
        return {
            "team_id": self.team_id,
            "group_topic": self.group_topic,
            "manager_topic": self.manager_topic,
            "agent_topics": self.agent_topics,
            "handlers_by_topic": list(self.handlers_by_topic.keys()),
            "queue_sizes": {
                "group": self.group_queue.qsize(),
                "manager": self.manager_queue.qsize(),
                "agents": {name: queue.qsize() for name, queue in self.agent_queues.items()}
            },
            "inbox_sizes": {
                name: len(messages) for name, messages in self.agent_inboxes.items()
            }
        }
    
    def __str__(self) -> str:
        return f"MessageRouter(team_id={self.team_id}, agents={list(self.agent_topics.keys())})" 