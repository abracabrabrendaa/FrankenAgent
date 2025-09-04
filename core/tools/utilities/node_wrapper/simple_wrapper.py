#!/usr/bin/env python3
"""
Simplified Node Wrapper for LangGraph 0.6.6
Clean, modular approach that delegates to mixins
"""

from typing import Dict, Any, Callable
from langgraph.types import Command

from .event_emitter import NodeEventEmitter
from .node_executor import NodeExecutor
from .scratch_manager import ScratchManager


def wrap_node_simple(node_config, node_function: Callable) -> Callable:
    """
    Simplified wrapper: delegates to mixins and focused utilities
    """
    # Initialize components
    event_emitter = NodeEventEmitter()
    executor = NodeExecutor()
    scratch_manager = ScratchManager()
    
    async def wrapped(state: Dict[str, Any], config=None, runtime=None):
        node_name = getattr(node_config, 'name', 'unknown')
        node_type = getattr(node_config, 'node_type', 'unknown')
        
        # 1. Emit node start event
        event_emitter.emit_node_start(node_name, node_type, node_config, state)
        
        try:
            # 2. Execute node with error handling
            result = await executor.execute_with_error_handling(
                node_function, state, config, runtime
            )
            
            # 3. Handle LangGraph Commands
            if isinstance(result, Command):
                event_emitter.emit_node_end(node_name, node_type, node_config, {"type": "Command"}, True)
                return result
            
            # 4. Apply mixin utilities (delegate to existing logic)
            if hasattr(node_config, 'apply_universal_utilities'):
                result = node_config.apply_universal_utilities(node_config, result, state)
            
            # 5. Build updates dict with only declared outputs (like original wrapper)
            updates = {}
            
            # Add declared outputs (public data for downstream nodes)
            for output_name in (node_config.outputs or []):
                if output_name in result:
                    updates[output_name] = result[output_name]
                # Check nested outputs for tool nodes
                elif node_type == "tool" and "outputs" in result and isinstance(result["outputs"], dict):
                    if output_name in result["outputs"]:
                        updates[output_name] = result["outputs"][output_name]
            
            # 6. Handle scratch namespace
            scratch_updates = scratch_manager.build_scratch_updates(
                node_name, result, node_type, node_config
            )
            
            # 7. Emit specialized events
            is_agent_node = node_type in ["agent", "langgraph_port", "autogen_port"]
            if is_agent_node:
                event_emitter.emit_agent_output(node_name, node_config, result)
            
            if node_type == "router" and "decision" in result:
                event_emitter.emit_router_decision(node_name, result.get("decision", {}))
            
            if node_type == "tool" and "tool_path" in result:
                event_emitter.emit_tool_execution(node_name, node_config, result, True)
            
            # 8. Emit node end event
            success = not any(k in result for k in ["error", "exception"]) and result.get("verdict") != "FAIL"
            event_emitter.emit_node_end(node_name, node_type, node_config, result, success)
            
            # 9. Return only mapped outputs + scratch (like original wrapper)
            return {**updates, **scratch_updates}
            
        except Exception:
            # Error handling is done by @capture_and_raise decorator in executor
            raise
    
    return wrapped
