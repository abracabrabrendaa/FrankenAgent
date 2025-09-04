#!/usr/bin/env python3
"""
Finalize Node Type Plugin
Handles finalize node creation that projects compact outputs (LangGraph best practice)
"""

from typing import Dict, Any, Callable
from core.workflows.main.utils.workflow_config import WorkflowNode
from core.frameworks.langgraph.node_types.base.node_type_registry import NodeTypePlugin
from core.frameworks.langgraph.node_types.base.mixins.universal_utilities_mixin_2 import UniversalUtilitiesMixin2

class FinalizeNodePlugin(NodeTypePlugin, UniversalUtilitiesMixin2):
    """Plugin for creating finalize node functions that project compact outputs"""
    
    @property
    def name(self) -> str:
        return "finalize"
    
    def create_node_function(self, node_config: WorkflowNode) -> Callable:
        """Create a finalize function that projects compact outputs instead of full state"""
        
        async def finalize_function(state: Dict[str, Any], config=None, runtime=None):
            # Get finalize configuration for custom projection
            finalize_config = getattr(node_config, 'config', {}) or {}
            
            # If specific outputs are configured, project only those
            if finalize_config.get('outputs'):
                projected_outputs = {}
                for output_key in finalize_config['outputs']:
                    if output_key in state:
                        projected_outputs[output_key] = state[output_key]
                    elif output_key.startswith('outputs.'):
                        # Handle nested output access (e.g., "outputs.answer")
                        nested_key = output_key.split('.', 1)[1]
                        if 'outputs' in state and nested_key in state['outputs']:
                            projected_outputs[output_key] = state['outputs'][nested_key]
                
                return {"outputs": projected_outputs}
            
            # Default projection: return compact business outputs
            # Keep full state in checkpoints but emit only essential data
            compact_outputs = {
                "outputs": {
                    "answer": state.get("answer"),
                    "verdict": state.get("verdict"),
                    "reason": state.get("reason"),
                    "suggestions": state.get("suggestions"),
                    "citations": state.get("citations", []),
                    "usage": state.get("usage", {}),
                },
                "meta": {
                    "workflow_name": state.get("workflow_name"),
                    "thread_id": state.get("thread_id"),
                    "iteration_count": state.get("iteration_count", 0),
                    "hitl_calls": state.get("hitl_calls", 0),
                }
            }
            
            # Add any explicitly declared outputs from node config
            if node_config.outputs:
                for output in node_config.outputs:
                    if output in state:
                        compact_outputs["outputs"][output] = state[output]
            
            return compact_outputs
        
        return finalize_function 