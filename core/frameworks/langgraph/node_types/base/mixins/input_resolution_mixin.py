#!/usr/bin/env python3
"""
Input Resolution Mixin
Handles artifact reference resolution in tool inputs
"""

from typing import Dict, Any, List
from core.workflows.main.utils.workflow_config import WorkflowNode
from core.tools.logging.core.manager import get_logger
from core.frameworks.langgraph.utils.artifact_store import UnifiedArtifactStore


class InputResolutionMixin:
    """Mixin for resolving artifact references in tool inputs"""
    
    def resolve_task_inputs(self, node_config: WorkflowNode, inputs: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Hybrid config-first resolver with runtime detection and smart fallbacks.
        Resolves artifact references in task inputs before task execution.
        """
        from core.frameworks.langgraph.utils.artifacts_io import resolve_any
        
        # Get artifact store from state or create new instance
        artifact_store = UnifiedArtifactStore()
        
        # 1. Explicit config (highest priority)
        explicit_keys = self._get_explicit_resolution_keys(node_config)
        
        # 2. Runtime detection (auto-resolve inputs that already contain artifact refs)
        detected_keys = self._detect_artifact_refs_in_inputs(inputs, exclude_keys=explicit_keys)
        
        # 3. Schema hints fallback (catch common patterns if 1&2 miss)
        pattern_keys = self._get_pattern_based_keys(inputs, exclude_keys=explicit_keys + detected_keys)
        
        # Combine all keys, deduplicate while preserving order
        all_keys = explicit_keys + detected_keys + pattern_keys
        keys_to_resolve = list(dict.fromkeys(all_keys))  # Preserves order, removes duplicates
        
        if keys_to_resolve:
            # Create a copy to avoid modifying the original inputs
            resolved_inputs = inputs.copy()
            
            # Resolve all identified keys
            for key in keys_to_resolve:
                if key in resolved_inputs:
                    resolved_inputs[key] = resolve_any(resolved_inputs[key], artifact_store)
            
            get_logger().emit("debug", message=f"Resolved inputs for {node_config.name}", 
                          category="input_resolution", node_name=node_config.name, 
                          explicit_keys=explicit_keys, detected_keys=detected_keys, 
                          pattern_keys=pattern_keys, total_resolved=len(keys_to_resolve))
            
            return resolved_inputs
        
        return inputs
    
    def _get_explicit_resolution_keys(self, node_config: WorkflowNode) -> List[str]:
        """Get resolution keys from explicit node config (highest priority)"""
        if hasattr(node_config, 'config') and node_config.config:
            return node_config.config.get("resolve_inputs", [])
        return []
    
    def _detect_artifact_refs_in_inputs(self, inputs: Dict[str, Any], exclude_keys: List[str]) -> List[str]:
        """Runtime detection: find inputs that already contain artifact references"""
        detected_keys = []
        
        for key, value in inputs.items():
            if key in exclude_keys:
                continue
                
            if self._contains_artifact_refs(value):
                detected_keys.append(key)
        
        return detected_keys
    
    def _contains_artifact_refs(self, value: Any) -> bool:
        """Check if a value contains any artifact references (efficient deep check)"""
        if isinstance(value, str):
            return value.startswith("artifact://")
        elif isinstance(value, (list, dict)):
            # Cheap deep check - avoid full traversal cost
            str_repr = str(value)[:2000]  # Limit to first 2KB
            return "artifact://" in str_repr
        return False
    
    def _get_pattern_based_keys(self, inputs: Dict[str, Any], exclude_keys: List[str]) -> List[str]:
        """Schema hints fallback: catch common artifact-containing key patterns"""
        # Don't use hardcoded patterns - let runtime detection handle it
        # This method is now just a fallback for edge cases
        return []
