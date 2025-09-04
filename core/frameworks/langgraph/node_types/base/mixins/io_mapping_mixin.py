#!/usr/bin/env python3
"""
I/O Mapping Mixin
Handles input/output mapping and debug logging
"""

from typing import Dict, Any
from core.workflows.main.utils.workflow_config import WorkflowNode
from core.tools.logging.core.manager import get_logger


class IOMappingMixin:
    """Mixin for I/O mapping and debug logging"""
    
    def _apply_io_mapping(self, node_config: WorkflowNode, result: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        """Apply I/O mapping utility - maps result/state to declared outputs for all node types"""
        updates = {}
        
        # Get field mapping from config (workflow_field -> tool_field)
        field_mapping = {}
        if hasattr(node_config, 'config') and node_config.config:
            field_mapping = node_config.config.get('field_mapping', {})
        
        # Add declared outputs (public data for downstream nodes)
        for output_name in (node_config.outputs or []):
            if output_name in result:
                # Direct field match - ALWAYS include (LangGraph reducer handles conflicts)
                updates[output_name] = result[output_name]
            elif output_name in field_mapping:
                # Config-driven field mapping: map tool field to workflow field (supports dotted paths)
                tool_path = field_mapping[output_name]  # may contain dots
                val = self._lookup(result, tool_path)
                if val is not None:
                    updates[output_name] = val
                    # Debug logging for field mapping
                    get_logger().emit("debug", message=f"Field mapping: {output_name} -> {tool_path}", category="io_mapping", 
                              path=tool_path, output_name=output_name, value=val)
            elif output_name in state:
                # Include fields from state that are in outputs but not in result
                # This allows passing through fields like current_cluster_name from search_terms
                updates[output_name] = state[output_name]
        
        # Return only the mapped updates (not the original result)
        return updates
    
    def _apply_debug_output_mapping(self, node_config: WorkflowNode, result: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        """Apply debug output mapping utility - logs output mapping for debugging (streamlined)"""
        display = state.get("_display")
        if not (display and hasattr(display, 'debug')):
            return result
        
        # Streamlined debug logging
        self._log_debug_mapping_summary(node_config, result, state)
        self._log_field_mapping_config(node_config)
        self._log_output_mapping_details(node_config, result, state)
        
        return result
    
    def _log_debug_mapping_summary(self, node_config: WorkflowNode, result: Dict[str, Any], state: Dict[str, Any]) -> None:
        """Log summary of debug mapping"""
        get_logger().emit("debug", message="Debug output mapping", category="io_mapping", 
                  node_name=node_config.name, expected_outputs=node_config.outputs,
                  available_in_result=list(result.keys()))
    
    def _log_field_mapping_config(self, node_config: WorkflowNode) -> None:
        """Log field mapping configuration if present"""
        field_mapping = {}
        if hasattr(node_config, 'config') and node_config.config:
            field_mapping = node_config.config.get('field_mapping', {})
        
        if field_mapping:
            get_logger().emit("debug", message="Field mapping configuration", category="io_mapping", field_mapping=field_mapping)
    
    def _log_output_mapping_details(self, node_config: WorkflowNode, result: Dict[str, Any], state: Dict[str, Any]) -> None:
        """Log detailed output mapping for each output"""
        field_mapping = {}
        if hasattr(node_config, 'config') and node_config.config:
            field_mapping = node_config.config.get('field_mapping', {})
        
        for output_name in (node_config.outputs or []):
            mapping_info = self._get_output_mapping_info(output_name, result, state, field_mapping)
            get_logger().emit("debug", message=f"Output {output_name}: {mapping_info['status']}", 
                      category="io_mapping", output_name=output_name, **mapping_info)
    
    def _get_output_mapping_info(self, output_name: str, result: Dict[str, Any], state: Dict[str, Any], field_mapping: Dict[str, str]) -> Dict[str, Any]:
        """Get mapping information for a specific output"""
        if output_name in result:
            return {"status": "found in result"}
        elif output_name in state:
            return {"status": "found in state"}
        elif output_name in field_mapping:
            tool_field = field_mapping[output_name]
            if tool_field in result:
                return {"status": f"mapped from tool field {tool_field}", "tool_field": tool_field}
            else:
                return {"status": f"mapped from tool field {tool_field} (not in result)", "tool_field": tool_field}
        else:
            return {"status": "not found in result, state, or field mapping"}
    
    def _lookup(self, data: Dict[str, Any], path: str) -> Any:
        """Dotted-path lookup: 'a.b.c' -> data['a']['b']['c']"""
        cur = data
        for part in path.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return None
            cur = cur[part]
        return cur
