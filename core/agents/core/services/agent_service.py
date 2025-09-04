#!/usr/bin/env python3
"""
Agent Service - Core service for agent management

This service provides agent management functionality using the thread registry
infrastructure and collaboration patterns.
"""

from typing import Dict, Any, Union, Optional, Tuple
from core.tools.logging import get_logger


class AgentService:
    """Consolidates workflow executor's agent creation and service bundling logic"""
    
    def __init__(self):
        self.logger = get_logger()
    
    def create_agent(self, agent_name: str, config: Optional[Dict[str, Any]] = None, 
                    services: Optional[Dict[str, Any]] = None, 
                    with_executor: bool = False, session_manager=None) -> Union[Any, Tuple[Any, dict]]:
        """
        Unified agent creation with optional services and executor creation.
        
        Args:
            agent_name: Name of the agent to create
            config: Configuration dictionary for agent initialization
            services: Optional services to inject into the agent
            with_executor: If True, return (executor, services) tuple for workflow execution
            session_manager: Optional shared session manager (used when with_executor=True)
            
        Returns:
            Agent instance or (executor, services) tuple if with_executor=True
        """
        config = config or {}
        services = services or {}
        
        # Create agent directly (no broken registry dependency)
        agent = self._create_agent_directly(agent_name, config)
        
        # If creating with executor (workflow execution mode)
        if with_executor:
            return self._create_executor_with_services(agent, config, session_manager)
        
        # Inject services if provided
        if services:
            self._inject_services(agent, services)
        
        return agent
    
    def _create_agent_directly(self, agent_name: str, config: Dict[str, Any]) -> Any:
        """Create agent directly without broken registry dependency"""
        # Try to resolve agent from thread registry first
        try:
            from core.tools.runtime.thread_registry import resolve
            # This would need the execution_id context - for now, fall back to direct import
            pass
        except ImportError:
            pass
        
        # Fallback: try direct import based on agent name
        try:
            module = None
            module_path = None
            
            # Simple agent resolution - look for common patterns
            if agent_name.startswith("master."):
                module_path = f"core.agents.master.{agent_name[7:]}"
                import importlib
                module = importlib.import_module(module_path)
            elif agent_name.startswith("specialized."):
                module_path = f"core.agents.specialized.{agent_name[13:]}"
                import importlib
                module = importlib.import_module(module_path)
            elif agent_name.startswith("generated."):
                module_path = f"core.agents.generated.{agent_name[10:]}"
                import importlib
                module = importlib.import_module(module_path)
            else:
                # Search in all directories when no prefix is specified
                search_paths = [
                    f"core.agents.master.{agent_name}",
                    f"core.agents.specialized.{agent_name}",
                    f"core.agents.generated.{agent_name}"
                ]
                
                for search_path in search_paths:
                    try:
                        import importlib
                        module = importlib.import_module(search_path)
                        module_path = search_path
                        break
                    except ImportError:
                        continue
                
                if module is None:
                    raise ImportError(f"Agent '{agent_name}' not found in any of the search paths: {search_paths}")
            
            # Look for agent class in module
            agent_class = None
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if hasattr(attr, '__bases__') and any('BaseAgent' in str(base) for base in attr.__bases__):
                    agent_class = attr
                    break
            
            if not agent_class:
                raise ValueError(f"No agent class found in module '{module_path}'")
            
            # Split config into BaseAgent init args vs LLM/runtime config
            from core.frameworks.langgraph.node_types.agent_nodes.agent_config_parser import split_agent_init_and_runtime
            init_args, runtime_config = split_agent_init_and_runtime(config)
            
            # Store runtime config on agent for services to use
            agent = agent_class(**init_args)
            agent._llm_config = runtime_config
            
            return agent
            
        except Exception as e:
            self.logger.emit("agent_creation_error",
                agent_name=agent_name,
                error_message=str(e)
            )
            raise ValueError(f"Failed to create agent '{agent_name}': {e}")
    
    def _create_executor_with_services(self, agent: Any, config: dict, session_manager=None) -> Tuple[Any, dict]:
        """
        Create executor with services bundle for workflow execution.
        
        This consolidates the workflow executor's _create_agent_with_services logic.
        """
        # Import corev2 services
        from core.agents.core.services import MemoryService, PromptService, InferenceService, TelemetryService
        from core.agents.core.services.context_assembler_service import ContextAssemblerService
        from core.session.session_manager import SessionManager
        
        # Use shared SessionManager if provided, otherwise create new one
        session_manager = session_manager or SessionManager()
        
        # Use stored LLM config from agent if available, otherwise fall back to full config
        llm_config = getattr(agent, '_llm_config', config)
        
        services = {
            "memory": MemoryService(session_manager),
            "prompt": PromptService(),
            "inference": InferenceService(defaults=llm_config),
            "telemetry": TelemetryService()
        }
        
        from core.agents.core.executor.agent_executor import AgentExecutor
        executor = AgentExecutor(
            agent=agent,
            assembler=ContextAssemblerService(),
            inference=services["inference"],
            telemetry=services["telemetry"],
            memory=services["memory"],
            prompt=services["prompt"]
        )
        
        return executor, services
    
    def _inject_services(self, agent: Any, services: Dict[str, Any]) -> None:
        """Inject services into agent if it has the corresponding attributes."""
        for service_name, service_instance in services.items():
            if hasattr(agent, service_name):
                setattr(agent, service_name, service_instance)
    
    def list_agents(self, agent_type: Optional[str] = None) -> list:
        """List all available agents (simplified - no broken registry dependency)."""
        # For now, return empty list - this can be enhanced later if needed
        return []
    
    def is_registered(self, agent_name: str) -> bool:
        """Check if an agent can be created (simplified check)."""
        try:
            # Try to create the agent to see if it works
            self._create_agent_directly(agent_name, {})
            return True
        except Exception:
            return False
    
    def get_agent_info(self, agent_name: str) -> Optional[Dict[str, Any]]:
        """Get information about an agent (simplified)."""
        try:
            # Try to create the agent to get info
            agent = self._create_agent_directly(agent_name, {})
            return {
                "name": agent_name,
                "class": type(agent).__name__,
                "module": type(agent).__module__
            }
        except Exception:
            return None


# Global instance for convenience
_agent_service: Optional[AgentService] = None

def get_agent_service() -> AgentService:
    """Get the global agent service instance."""
    global _agent_service
    if _agent_service is None:
        _agent_service = AgentService()
    return _agent_service
