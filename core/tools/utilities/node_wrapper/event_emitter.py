#!/usr/bin/env python3
"""
Node Event Emitter
Handles all event emission for node execution
"""

import copy
from typing import Dict, Any
from core.tools.logging.core.manager import get_logger


class NodeEventEmitter:
    """Handles event emission for node execution"""
    
    def __init__(self):
        self.logger = get_logger()
    
    def _log_view(self, state: dict) -> dict:
        """Create a thin, safe projection of state for logging"""
        keys = ("iteration_count", "user_request", "goal", "workflow_context", "refinement_notes", "scratch")
        out = {k: state[k] for k in keys if k in state}
        
        # Summarize scratch to avoid huge blobs
        s = out.get("scratch")
        if isinstance(s, dict):
            out["scratch"] = {k: ("<obj>" if not isinstance(v, (str, int, float, bool, dict, list)) else v)
                              for k, v in list(s.items())[:10]}
        
        return out
    
    def _get_display_name(self, node_config, node_type):
        """Get display name for node"""
        if node_type in ["agent", "langgraph_port", "autogen_port"] and hasattr(node_config, 'agent'):
            agent_cfg = node_config.agent
            return agent_cfg.get('name') if isinstance(agent_cfg, dict) else agent_cfg
        elif node_type == "tool" and hasattr(node_config, 'tool'):
            return f"Tool: {node_config.tool}"
        elif node_type == "hitl":
            return "HITL Decision"
        elif node_type == "router":
            return "Router Logic"
        elif node_type == "refine":
            return "Refinement Logic"
        else:
            return node_config.name
    
    def emit_node_start(self, node_name: str, node_type: str, node_config, state: Dict[str, Any]):
        """Emit node start event"""
        display_name = self._get_display_name(node_config, node_type)
        payload_inputs = self._log_view(state)
        
        self.logger.emit('node_start', 
            node_name=node_name,
            agent_name=display_name if node_type == "agent" else None,
            inputs=copy.deepcopy(payload_inputs),
            origin="node_wrapper"
        )
    
    def emit_node_end(self, node_name: str, node_type: str, node_config, result: Dict[str, Any], success: bool):
        """Emit node end event"""
        display_name = self._get_display_name(node_config, node_type)
        is_agent_node = node_type in ["agent", "langgraph_port", "autogen_port"]
        
        self.logger.emit('node_end', 
            node_name=node_name, 
            agent_name=display_name if is_agent_node else None, 
            success=success, 
            error=None, 
            result=result, 
            origin="node_wrapper"
        )
    
    def emit_agent_output(self, node_name: str, node_config, result: Dict[str, Any]):
        """Emit agent output event"""
        display_name = self._get_display_name(node_config, "agent")
        
        # Get field mapping from node config
        field_mapping = {}
        if hasattr(node_config, 'config') and node_config.config:
            field_mapping = node_config.config.get('field_mapping', {})
        
        self.logger.emit('agent_output', 
            node_name=node_name, 
            agent_name=display_name, 
            output=result,
            config={
                "outputs": node_config.outputs,
                "field_mapping": field_mapping
            }
        )
    
    def emit_router_decision(self, node_name: str, decision: Dict[str, Any]):
        """Emit router decision event"""
        if isinstance(decision, dict) and decision.get("next"):
            self.logger.emit('decision', 
                node_name=node_name,
                next=decision.get("next"),
                reason=decision.get("reason"),
                origin="node_wrapper"
            )
    
    def emit_tool_execution(self, node_name: str, node_config, result: Dict[str, Any], success: bool):
        """Emit tool execution event"""
        if "tool_path" in result:
            self.logger.emit('tool_execution', 
                node_name=node_name,
                tool_name=getattr(node_config, 'tool', 'unknown'),
                tool_path=result.get("tool_path"),
                success=success,
                origin="node_wrapper"
            )
