#!/usr/bin/env python3
"""
Node Type Plugin Registry
Replaces hardcoded node type handling with a plugin-based system
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Callable, Optional
from core.workflows.main.utils.workflow_config import WorkflowNode

class NodeTypePlugin(ABC):
    """Base interface for node type plugins"""
    
    @abstractmethod
    def create_node_function(self, node_config: WorkflowNode) -> Callable:
        """Create a node function from configuration"""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Node type name"""
        pass

class NodeTypeRegistry:
    """Registry for node type plugins"""
    
    def __init__(self):
        self.node_types: Dict[str, NodeTypePlugin] = {}
        self._registered_types: set = set()  # Track what's been registered
    
    def register_node_type(self, name: str, plugin: NodeTypePlugin) -> None:
        """Register a node type plugin with deduplication"""
        if name not in self._registered_types:
            self.node_types[name] = plugin
            self._registered_types.add(name)
        else:
            # Update without logging duplicate
            self.node_types[name] = plugin
    
    def get_node_type(self, name: str) -> Optional[NodeTypePlugin]:
        """Get a node type plugin by name"""
        return self.node_types.get(name)
    
    def create_node_function(self, node_config: WorkflowNode) -> Callable:
        """Create a node function using the appropriate plugin"""
        node_type = node_config.node_type or "agent"  # Default to agent
        
        if node_type in self.node_types:
            base_function = self.node_types[node_type].create_node_function(node_config)
            
            async def telemetry_wrapped_node(state: Dict[str, Any], config=None, runtime=None) -> Dict[str, Any]:
                # 🆕 GENERIC WORKFLOW-LEVEL CONFIGURATION INJECTION
                # Each plugin handles its own workflow-level config
                workflow_config = state.get("workflow_config", {})
                
                # Add workflow config to state for plugins to access
                state["_workflow_config"] = workflow_config
                
                # Call base function with appropriate signature for LangGraph 0.6+
                if config is None:
                    return await base_function(state)
                else:
                    return await base_function(state, config, runtime)
            
            return telemetry_wrapped_node
        else:
            raise ValueError(f"Unknown node type: {node_type}")
        
    def add_node_to_workflow(self, workflow, node_config: WorkflowNode, node_function: Callable):
        """Utility layer handles ALL node addition logic - builder stays dumb"""
        from core.tools.utilities.node_wrapper import wrap_node_simple
        
        # Wrap with all utilities (display, plugins, postprocess) - LangGraph 0.5.1 compliant
        wrapped_with_utilities = wrap_node_simple(node_config, node_function)
        workflow.add_node(node_config.name, wrapped_with_utilities)
    
    def get_available_types(self) -> list[str]:
        """Get list of available node types"""
        return list(self.node_types.keys())

# Global registry
_node_type_registry = NodeTypeRegistry()
_default_types_registered = False  # Track if defaults have been registered

def get_node_type_registry() -> NodeTypeRegistry:
    """Get the global node type registry"""
    return _node_type_registry

def register_default_node_types():
    """Register default node type plugins with deduplication"""
    global _default_types_registered
    
    # Only register and log once per session
    if not _default_types_registered:
        registry = get_node_type_registry()
        
        # Import and register all default plugins
        from core.frameworks.langgraph.node_types.hitl_nodes.hitl_canary_node import HITLCanaryNodePlugin
        from core.frameworks.langgraph.node_types.hitl_nodes.hitl_gate_plugin import HitlGatePlugin  # NEW
        from core.frameworks.langgraph.node_types.router_nodes.router_node_type_plugin import RouterNodePlugin
        from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_node_type_plugin import TaskToolPlugin
        from core.frameworks.langgraph.node_types.tool_nodes.llm_tools.llm_toolnode_plugin import LLMToolNodePlugin
        from core.frameworks.langgraph.node_types.crewai_nodes.crewai_node_type_plugin import CrewAINodePlugin
        from core.frameworks.langgraph.node_types.finalize_nodes.finalize_node_type_plugin import FinalizeNodePlugin
        
        # Import and register port plugins
        from core.frameworks.langgraph.node_types.agent_nodes.langgraph_port_plugin import LangGraphPortPlugin
        from core.frameworks.langgraph.node_types.agent_nodes.autogen_port_plugin import AutoGenPortPlugin
        
        # Import and register tee node plugin
        from core.frameworks.langgraph.core.graph.tee_node import tee_node
        
        registry.register_node_type("hitl_canary", HITLCanaryNodePlugin())
        registry.register_node_type("hitl_gate", HitlGatePlugin())  # NEW
        registry.register_node_type("router", RouterNodePlugin())
        registry.register_node_type("task", TaskToolPlugin())
        registry.register_node_type("llm_toolnode", LLMToolNodePlugin())
        registry.register_node_type("crewai", CrewAINodePlugin())
        registry.register_node_type("finalize", FinalizeNodePlugin())
        
        # Register port plugins
        registry.register_node_type("langgraph_port", LangGraphPortPlugin())
        registry.register_node_type("autogen_port", AutoGenPortPlugin())
        
        # Register tee node plugin
        class TeeNodePlugin(NodeTypePlugin):
            def create_node_function(self, node_config):
                return tee_node
            @property
            def name(self):
                return "tee"
        
        registry.register_node_type("tee", TeeNodePlugin())
        
        _default_types_registered = True
    else:
        # Subsequent calls just return without logging
        pass 