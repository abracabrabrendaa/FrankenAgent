#!/usr/bin/env python3
"""
Node Executor
Handles node execution with error handling
"""

from typing import Dict, Any, Callable
from core.tools.error.error_wrappers import capture_and_raise


class NodeExecutor:
    """Handles node execution with error handling"""
    
    async def execute_with_error_handling(self, node_function: Callable, state: Dict[str, Any], 
                                        config=None, runtime=None) -> Dict[str, Any]:
        """Execute node function with error capture"""
        
        @capture_and_raise("node")
        async def execute_node(state: Dict[str, Any]):
            # Early stop guard to avoid new interrupts after EXIT
            if state.get("_stop_requested") is True:
                return {}
            
            # Call base function with appropriate signature for LangGraph 0.6+
            if config is None:
                return await node_function(state)
            else:
                return await node_function(state, config, runtime)
        
        return await execute_node(state)
