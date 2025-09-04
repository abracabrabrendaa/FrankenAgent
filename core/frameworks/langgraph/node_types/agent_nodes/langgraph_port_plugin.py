#!/usr/bin/env python3
"""
LangGraph Port Plugin - Node type plugin for LangGraph port integration (this is agent node type plugin v2)
"""

from typing import Dict, Any, Callable
from core.workflows.main.utils.workflow_config import WorkflowNode
from core.frameworks.langgraph.node_types.base.node_type_registry import NodeTypePlugin
from core.frameworks.langgraph.node_types.base.mixins.universal_utilities_mixin_2 import UniversalUtilitiesMixin2
from core.tools.logging.utils.tokentracking import TokenTrackingOrchestrator
from core.tools.runtime.thread_registry import resolve

class LangGraphPortPlugin(UniversalUtilitiesMixin2, NodeTypePlugin):
    """Node type plugin for LangGraph port integration"""
    
    def __init__(self):
        super().__init__()
        self._defaults = TokenTrackingOrchestrator()
    
    def create_node_function(self, node_config: WorkflowNode) -> Callable:
        """Create a node function that uses LangGraph port"""
        
        # Get agent name for validation
        if not node_config.agent:
            raise ValueError(f"Agent configuration missing for node {node_config.name}")
        agent_name = node_config.agent["name"]
        
        async def node_function(state: Dict[str, Any], config=None, runtime=None) -> Dict[str, Any]:
            # PROOF/STATE: Log state keys for debugging
            # Use lazy resolver to create agent on-demand
            thread_id = state.get("thread_id")
            
            if not thread_id:
                raise ValueError("No thread_id found in state")
            
            try:
                # Use lazy resolver to create agent via factory
                port = resolve(thread_id, f"agent.{agent_name}")
            except Exception as e:
                raise ValueError(f"Failed to resolve agent '{agent_name}' for thread {thread_id}: {e}")
            
            # Prepare inputs from state
            inputs = {}
            for input_name in (node_config.inputs or []):
                if input_name in state:
                    inputs[input_name] = state[input_name]

            # Execute through port - AgentExecutor requires engine and mode parameters
            raw_result = await port.execute(engine="langgraph", mode="workflow", inputs=inputs)
            
            self._defaults.track_tokens({
                "context": {"agent": agent_name},
                "result": raw_result
            })

            result = self.apply_universal_utilities(node_config, raw_result, state)
            return result
        return node_function
    @property
    def name(self) -> str:
        return "langgraph_port" 