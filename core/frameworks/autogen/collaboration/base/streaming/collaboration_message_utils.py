"""
Collaboration Message Utilities

Handles message routing setup and agent container management.
"""

import uuid
from typing import Dict, Any, List, Callable, Awaitable
from core.frameworks.autogen.collaboration.base.streaming.message_router import MessageRouter
from core.frameworks.autogen.collaboration.base.streaming.agent_container import AgentContainer


class CollaborationMessageUtils:
    """Utilities for collaboration message routing and container management."""
    
    @staticmethod
    def create_message_router() -> MessageRouter:
        """Create and configure message router for collaboration."""
        team_id = str(uuid.uuid4())
        return MessageRouter(team_id)
    
    @staticmethod
    def create_agent_containers(agents: Dict[str, Any], message_router: MessageRouter) -> Dict[str, AgentContainer]:
        """Create agent containers with message routing topics."""
        agent_containers = {}
        
        for agent_name, agent in agents.items():
            topic = message_router.register_agent(agent_name)
            container = AgentContainer(agent, topic, agent_name)
            agent_containers[agent_name] = container
            
        return agent_containers
    
    @staticmethod
    def setup_agent_containers_with_streaming(agents: Dict[str, Any], 
                                             message_router: MessageRouter,
                                             streaming_manager) -> Dict[str, AgentContainer]:
        """Create agent containers with streaming support (for composition root use)."""
        agent_containers = {}
        
        for agent_name, agent in agents.items():
            topic = message_router.register_agent(agent_name)
            container = AgentContainer(agent, topic, agent_name, streaming_manager)
            agent_containers[agent_name] = container
            
        return agent_containers
    
    @staticmethod
    def setup_message_routing(message_router: MessageRouter, agent_containers: Dict[str, AgentContainer]) -> None:
        """Setup complete message routing infrastructure."""
        # Register all agents
        for agent_name, container in agent_containers.items():
            message_router.register_agent(agent_name)
        
        # Setup subscriptions
        for agent_name, container in agent_containers.items():
            message_router.subscribe_to_group(agent_name, container.handle_message)
            message_router.subscribe_to_manager(agent_name, container.handle_message)
    
    @staticmethod
    def setup_response_callbacks(agent_containers: Dict[str, AgentContainer], 
                               response_handler: Callable[[Any], Awaitable[None]]) -> None:
        """Setup response callbacks for all agent containers."""
        for container in agent_containers.values():
            container.set_response_callback(response_handler)
    
    @staticmethod
    def deactivate_containers(agent_containers: Dict[str, AgentContainer]) -> None:
        """Deactivate all agent containers."""
        for container in agent_containers.values():
            container.deactivate()
    
    @staticmethod
    def setup_collaboration_with_streaming(agents: Dict[str, Any]) -> tuple[Dict[str, AgentContainer], MessageRouter, Any]:
        """
        Setup complete collaboration infrastructure with streaming support.
        
        Args:
            agents: Dictionary of agent_name -> agent_instance
            
        Returns:
            tuple: (agent_containers, message_router, streaming_manager)
        """
        # Create infrastructure components
        message_router = CollaborationMessageUtils.create_message_router()
        
        # Create streaming manager
        from core.frameworks.autogen.collaboration.base.streaming.streaming_manager import StreamingManager
        streaming_manager = StreamingManager()
        
        # Create containers with streaming support
        agent_containers = CollaborationMessageUtils.setup_agent_containers_with_streaming(
            agents, message_router, streaming_manager
        )
        
        # Register agents with streaming manager
        for agent_name in agents.keys():
            streaming_manager.register_agent(agent_name)
        
        return agent_containers, message_router, streaming_manager

