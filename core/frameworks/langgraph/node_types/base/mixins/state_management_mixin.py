#!/usr/bin/env python3
"""
State Management Mixin
Handles state validation, size limits, and observability
"""

import json
from datetime import datetime
from typing import Dict, Any
from core.workflows.main.utils.workflow_config import WorkflowNode
from core.tools.logging.core.manager import get_logger


class StateManagementMixin:
    """Mixin for state management and validation"""
    
    def _apply_allow_list_check(self, node_config: WorkflowNode, result: Dict[str, Any]) -> Dict[str, Any]:
        """Enforce node output allow-list at runtime (deny-by-default)"""
        declared_outputs = set(node_config.outputs or [])
        extra_keys = set(result.keys()) - declared_outputs
        
        # DEBUG: Log what's happening
        get_logger().emit("debug", message=f"Allow-list check for node {node_config.name}", 
                      category="allow_list", 
                      declared_outputs=list(declared_outputs),
                      result_keys=list(result.keys()),
                      extra_keys=list(extra_keys))
        
        if extra_keys:
            raise RuntimeError(f"Node {node_config.name} emitted undeclared keys: {extra_keys}")
        
        return result
    
    def _apply_shape_validation(self, node_config: WorkflowNode, result: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        """Validate shapes on reused keys to prevent drift"""
        for key, value in result.items():
            if key in state and hasattr(node_config, 'shape_validators'):
                shape_validators = getattr(node_config, 'shape_validators', {})
                if isinstance(shape_validators, dict):
                    validator = shape_validators.get(key)
                    if validator and callable(validator):
                        validator(value, state[key])
        
        return result
    
    def _apply_state_size_cap(self, node_config: WorkflowNode, result: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        """Hard cap state size after each node"""
        workflow_config = state.get("_workflow_config", {})
        max_size = workflow_config.get("max_state_size", 50000)  # 50KB default
        
        # Compute serialized size of just the result (not the entire state)
        # This avoids circular references while still catching large additions
        try:
            serialized = json.dumps(result, default=str)
            size = len(serialized.encode())
            
            if size > max_size:
                large_keys = [k for k, v in result.items() 
                             if isinstance(v, str) and len(v.encode()) > 1000]
                raise RuntimeError(
                    f"Result size {size} exceeds limit {max_size}. "
                    f"Consider artifactizing: {large_keys}"
                )
        except (TypeError, ValueError) as e:
            # If serialization fails, log warning but don't fail the workflow
            get_logger().emit("warning", message=f"Could not compute state size: {e}", 
                          category="state_size_cap", node_name=node_config.name)
        
        return result
    
    def _apply_diff_tracking(self, node_config: WorkflowNode, result: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        """Track node diffs for observability"""
        # Create a copy of node_diffs to avoid circular references
        node_diffs = state.get("_node_diffs", {}).copy()
        
        # Store only essential info to avoid circular references
        node_diffs[node_config.name] = {
            "keys": list(result.keys()),
            "timestamp": datetime.now().isoformat(),
            "node_type": getattr(node_config, 'node_type', 'unknown')
        }
        
        result["_node_diffs"] = node_diffs
        
        return result
