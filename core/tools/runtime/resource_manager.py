#!/usr/bin/env python3
"""
Resource Manager - Dependency injection container for heavy resources and agent loading
Per-thread instance management for non-serializable objects like HTTP clients, DB connections, and agents
"""

import asyncio
import inspect
from typing import Any, Callable, Awaitable
from core.agents.core.services.agent_service import AgentService
from core.tools.logging.core.manager import get_logger

def _logger():
    return get_logger()

class ResourceManager:
    """Per-thread resource manager for heavy clients, connections, and agents"""
    
    def __init__(self):
        self._cache = {}
        self._lock = asyncio.Lock()
        self.agent_service = AgentService()
    
    async def get(self, key: tuple, factory: Callable[[], Awaitable[Any]]) -> Any:
        """Get or create resource instance"""
        if key in self._cache:
            return self._cache[key]
        
        async with self._lock:
            if key in self._cache:
                return self._cache[key]
            instance = await factory()
            self._cache[key] = instance
            return instance
    
    async def close_all(self):
        """Cleanup all resources"""
        for key, obj in self._cache.items():
            # Check for actual callable close methods, not Mock objects
            aclose_method = getattr(obj, "aclose", None)
            close_method = getattr(obj, "close", None)
            
            # Prefer aclose if it's a real coroutine function, otherwise use close
            if aclose_method and callable(aclose_method) and asyncio.iscoroutinefunction(aclose_method):
                closer = aclose_method
            elif close_method and callable(close_method):
                closer = close_method
            else:
                closer = None
            
            if closer:
                result = closer()
                if inspect.iscoroutine(result):
                    await result
                # For sync close methods, result is None, so no await needed
        
        # Clear cache after cleanup
        self._cache.clear()
    
    def attach(self, execution_id: str, config: Any) -> None:
        """Attach lazy agent resolution to an execution
        
        Args:
            execution_id: Unique execution identifier
            config: WorkflowConfig with engine and agent specifications
        """
        from core.tools.runtime.thread_registry import register_factories
        
        # Log execution details for debugging
        _logger().debug("ResourceManager.attach() called with:", 
                       execution_id=execution_id,
                       engine=config.engine,
                       agents=config.agents if hasattr(config, 'agents') else None,
                       nodes=config.nodes if hasattr(config, 'nodes') else None)
        
        factories = {}
        
        # ✅ COMPLETELY DYNAMIC: Use engine configuration for agent discovery
        try:
            from core.engines import EngineRegistry
            engine_registry = EngineRegistry()
            engine_config = engine_registry.get_engine(config.engine)
            
            # Log engine configuration details for debugging
            _logger().debug("Engine configuration retrieved:", 
                           engine=config.engine,
                           port_type=engine_config.port.type if engine_config.port else None,
                           port_class=engine_config.port.class_name if engine_config.port else None)
            
            # Determine agent sources based on engine configuration
            if engine_config.port and engine_config.port.type == "autogen":
                # AutoGen engines use config.agents
                if hasattr(config, 'agents') and config.agents:
                    for agent_name in config.agents.keys():
                        factories[f"agent.{agent_name}"] = lambda name=agent_name: self._build_agent(name, config, config.engine)
            else:
                # LangGraph engines use config.nodes
                for node in config.iter_nodes():
                    if node.agent:
                        agent_name = node.agent.get("name", node.name)
                        factories[f"agent.{agent_name}"] = lambda name=agent_name: self._build_agent(name, config, config.engine)
                        
        except Exception as e:
            _logger().warning(f"   Engine config failed: {e}")
            # Fallback to dynamic port factory if engine config fails
            if hasattr(config, 'agents') and config.agents:
                # Assume AutoGen-style if agents field exists
                for agent_name in config.agents.keys():
                    factories[f"agent.{agent_name}"] = lambda name=agent_name: self._build_agent(name, config, config.engine)
            else:
                # Assume LangGraph-style if nodes field exists
                for node in config.iter_nodes():
                    if node.agent:
                        agent_name = node.agent.get("name", node.name)
                        factories[f"agent.{agent_name}"] = lambda name=agent_name: self._build_agent(name, config, config.engine)
        
        # Register workflow_config factory for HITL nodes and other components
        factories["workflow_config"] = lambda: config
        
        _logger().info(f"   Created {len(factories)} factories: {list(factories.keys())}")
        register_factories(execution_id, factories)
    
    def _build_agent(self, agent_name: str, config: Any, engine: str) -> Any:
        """Build agent by name and wrap in appropriate port using engine configuration
        
        Args:
            agent_name: Name of the agent to create
            config: WorkflowConfig with agent specifications
            engine: Engine type (e.g., "langgraph", "autogen")
            
        Returns:
            Agent wrapped in appropriate port based on engine configuration
        """
        # Get agent config from workflow
        agent_config = {}
        if hasattr(config, 'agents') and agent_name in config.agents:
            agent_config.update(config.agents[agent_name])
        
        # Create agent with executor using AgentService
        executor, _ = self.agent_service.create_agent(
            agent_name, 
            config=agent_config, 
            with_executor=True
        )
        
        # ✅ EMIT AGENT_REGISTRATION EVENT: Track successful lazy agent creation
        try:
            _logger().emit("agent_registration",
                agent_name=agent_name,
                agent_type="generated",  # Lazy-loaded agents are typically generated
                success=True,
                config_type=agent_config.get("config_type", "default"),
                module_path=f"core.agents.{agent_name}",
                class_name=type(executor).__name__
            )
        except Exception as e:
            # Don't fail agent creation if event emission fails
            _logger().warning(f"Failed to emit agent_registration event for {agent_name}: {e}")
        
        # ✅ COMPLETELY DYNAMIC: Use engine configuration for port creation
        try:
            from core.engines import EngineRegistry
            engine_registry = EngineRegistry()
            engine_config = engine_registry.get_engine(engine)
            
            if engine_config.port:
                # Use engine's port configuration
                port_class = self._get_port_class(engine_config.port.class_name)
                port_config = engine_config.port.config
                
                # Handle port-specific configuration dynamically
                if port_config.get("mode_field"):
                    # Get mode from config field specified in engine config
                    mode_field = port_config["mode_field"]
                    mode = getattr(config, mode_field, port_config.get("default_mode", "chat"))
                    return port_class(executor, mode=mode)
                else:
                    # No special configuration needed
                    return port_class(executor)
            else:
                # Fallback: create port directly based on engine type
                return self._create_port_directly(engine, executor)
                
        except Exception as e:
            # Fallback: create port directly if engine config fails
            try:
                return self._create_port_directly(engine, executor)
            except Exception as port_error:
                raise ValueError(f"Port creation failed for engine '{engine}': {port_error}")
    
    def _get_port_class(self, class_name: str) -> Any:
        """Dynamically get port class by name"""
        try:
            # Try direct import from core.workflows.main.ports package
            import importlib
            port_module = importlib.import_module("core.workflows.main.ports")
            return getattr(port_module, class_name)
            
        except (ImportError, AttributeError) as e:
            raise ValueError(f"Port class '{class_name}' not found: {e}")
    
    def _create_port_directly(self, engine: str, executor: Any) -> Any:
        """Create port directly based on engine type without factory dependency"""
        try:
            if engine == "autogen":
                from core.workflows.main.ports.autogen_port import AutoGenPort
                return AutoGenPort(executor)
            elif engine == "langgraph":
                # LangGraph doesn't need port wrapping - return executor directly
                # The plugin system handles LangGraph integration
                return executor
            else:
                # Unknown engine - return executor directly
                return executor
                
        except ImportError as e:
            # If port creation fails, return executor directly
            _logger().warning(f"Port creation failed for engine '{engine}', returning executor directly: {e}")
            return executor
