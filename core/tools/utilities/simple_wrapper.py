#!/usr/bin/env python3
"""
Simple Node Wrapper for LangGraph 0.6.6
Follows the upgrade guide recommendations:
- Uses scratch namespace for node-private data
- Moves side effects before state updates
- Returns only what nodes update
"""

from typing import Dict, Any, Callable
from datetime import datetime


from core.tools.error.error_wrappers import capture_and_raise
from core.tools.logging.core.manager import get_logger
from langgraph.types import Command
from opentelemetry import trace
from core.frameworks.langgraph.utils.state_trace import (
    snapshot_state,
    shallow_diff,
    emit_mutations_from_updates,
)


def _log_view(state: dict) -> dict:
    """Create a thin, safe projection of state for logging.
    
    Small, stable allowlist—keeps logs useful and safe.
    Prevents leakage of config/agents and shrinks logs.
    """
    # Core workflow fields that are safe and useful
    keys = ("iteration_count", "user_request", "goal", "workflow_context", "refinement_notes", "scratch")
    out = {k: state[k] for k in keys if k in state}
    
    # Optionally summarize scratch to avoid huge blobs
    s = out.get("scratch")
    if isinstance(s, dict):
        out["scratch"] = {k: ("<obj>" if not isinstance(v, (str, int, float, bool, dict, list)) else v)
                          for k, v in list(s.items())[:10]}
    
    return out


def wrap_node_simple(node_config, node_function: Callable) -> Callable:
    """
    Simple wrapper: only display and plugin hooks.
    Uses scratch namespace to avoid complex state management.
    
    HITL wrapper is DISABLED - no human intervention will occur.
    """
    async def wrapped(state: Dict[str, Any], config=None, runtime=None):
        node_name = getattr(node_config, 'name', 'unknown')
        node_type = getattr(node_config, 'node_type', 'unknown')
        
        # Determine display name
        display_name = _get_display_name(node_config, node_type)
        # --- SIDE EFFECTS: Node Start (before state updates) ---
        # Always emit node_start event using unified logging with thin inputs
        import copy
        payload_inputs = _log_view(state)

        get_logger().emit('node_start', 
            node_name=node_name,
            agent_name=display_name if node_type == "agent" else None,
            inputs=copy.deepcopy(payload_inputs),   # defensive: immutable snapshot
            origin="simple_wrapper"
        )
        
        # Create wrapped node function with error capture
        @capture_and_raise("node")
        async def execute_node(state: Dict[str, Any], node_name: str, node_config: Any):
            # Early stop guard to avoid new interrupts after EXIT
            if state.get("_stop_requested") is True:
                return {}
            # Call base function with appropriate signature for LangGraph 0.6+
            if config is None:
                return await node_function(state)
            else:
                return await node_function(state, config, runtime)
        
        try:
            # Optional state tracing
            import os
            enable_trace = os.environ.get('ENABLE_STATE_TRACE', 'false').lower() == 'true'
            before_snapshot = snapshot_state(state) if enable_trace else None
            tracer = trace.get_tracer("agno-mvp.langgraph.state") if enable_trace else None
            span_cm = tracer.start_as_current_span(f"lg.node.{node_name}") if tracer else None
            if span_cm is not None:
                span = span_cm.__enter__()
                if span is not None:
                    span.set_attribute("lg.node", node_name)

            # Execute node function with error capture
            result = await execute_node(state, node_name, node_config)
            
            # If node returned a LangGraph Command, pass it through (router/tools may do this)
            if isinstance(result, Command):
                # Minimal end event without attempting to serialize Command fully
                is_agent_node = node_type in ["agent", "langgraph_port", "autogen_port"]
                get_logger().emit('node_end', node_name=node_name, agent_name=display_name if is_agent_node else None, success=True, error=None, result={"type": "Command"}, origin="simple_wrapper")
                return result

            # --- SIDE EFFECTS: Node End (after execution) ---
            # Check if this is an agent node (including port-based agents)
            is_agent_node = node_type in ["agent", "langgraph_port", "autogen_port"]
            
            # Always emit agent_output for agent nodes using unified logging
            if is_agent_node:
                # Get agent config from node_config
                if hasattr(node_config, 'agent'):
                    if isinstance(node_config.agent, dict):
                        pass
                    else:
                        # Handle string agent names
                        pass
                
                # Get field mapping from node config
                field_mapping = {}
                if hasattr(node_config, 'config') and node_config.config:
                    field_mapping = node_config.config.get('field_mapping', {})
                
                # Pass field mapping to display system for dynamic rendering
                get_logger().emit('agent_output', 
                    node_name=node_name, 
                    agent_name=display_name, 
                    output=result,
                    config={
                        "outputs": node_config.outputs,
                        "field_mapping": field_mapping
                    }
                )
            
            # Always emit node_end event using unified logging
            success = not any(k in result for k in ["error", "exception"]) and result.get("verdict") != "FAIL"
            get_logger().emit('node_end', node_name=node_name, agent_name=display_name if is_agent_node else None, success=success, error=None, result=result, origin="simple_wrapper")
            

            
            # Special handling for router nodes - emit decision events
            if node_type == "router" and "decision" in result:
                decision = result.get("decision", {})
                if isinstance(decision, dict) and decision.get("next"):
                    get_logger().emit('decision', 
                        node_name=node_name,
                        next=decision.get("next"),
                        reason=decision.get("reason"),
                        origin="simple_wrapper"
                    )
                    # debug.log(f"Router decision emitted", category="router", 
                    #           node_name=node_name, next=decision.get("next"), reason=decision.get("reason"))
            
            # Special handling for tool nodes - emit tool path tracking
            if node_type == "tool" and "tool_path" in result:
                get_logger().emit('tool_execution', 
                    node_name=node_name,
                    tool_name=getattr(node_config, 'tool', 'unknown'),
                    tool_path=result.get("tool_path"),  # "compiled" or "legacy"
                    success=success,
                    origin="simple_wrapper"
                )
            
            
            
            # --- BUILD UPDATES: Return only what this node updates ---
            updates = {}
            
            # Add to scratch unless disabled. DEFAULT: agents True, tools False.
            record_scratch_default = (node_type not in ["tool", "router"])
            record_scratch = record_scratch_default
            if hasattr(node_config, 'config') and node_config.config is not None:
                record_scratch = node_config.config.get('record_scratch', record_scratch_default)
            
            if record_scratch:
                updates["scratch"] = {
                    node_name: {
                        "result": result,
                        "executed_at": datetime.now().isoformat(),
                        "node_type": node_type
                    }
                }
            
            # Add declared outputs (public data for downstream nodes)
            for output_name in (node_config.outputs or []):
                # Check direct result first
                if output_name in result:
                    updates[output_name] = result[output_name]
                # Check nested outputs for tool nodes
                elif node_type == "tool" and "outputs" in result and isinstance(result["outputs"], dict):
                    if output_name in result["outputs"]:
                        updates[output_name] = result["outputs"][output_name]
            
            # No special 'notifications' state writes. Notifications are side-effects only.

            # Emit mutations and node-level diff if tracing enabled
            if enable_trace and before_snapshot is not None and updates is not None:
                current_span = trace.get_current_span()
                emit_mutations_from_updates(
                    current_span,
                    run_id=(state.get("execution_id") or state.get("thread_id")),
                    before=before_snapshot,
                    updates=updates,
                )
                after_snapshot = {**before_snapshot, **updates}
                diff = shallow_diff(before_snapshot, after_snapshot)
                if diff:
                    current_span.add_event("state.diff", {"keys.changed": ",".join(diff.keys())})

                # Optional validation hook (config-driven)
                try:
                    node_val_cfg = None
                    if hasattr(node_config, 'config') and node_config.config:
                        node_val_cfg = node_config.config.get('state_validation')
                    wf_val_cfg = state.get('_workflow_config', {}).get('state_validation') if isinstance(state.get('_workflow_config'), dict) else None
                    val_cfg = node_val_cfg or wf_val_cfg
                    if isinstance(val_cfg, dict):
                        ok = True
                        reasons = []
                        req = val_cfg.get('required_keys') or []
                        for k in req:
                            if k not in after_snapshot:
                                ok = False
                                reasons.append(f"missing:{k}")
                        types_map = val_cfg.get('types') or {}
                        for k, tname in types_map.items():
                            if k in after_snapshot:
                                actual = after_snapshot[k]
                                if tname and type(actual).__name__ != str(tname):
                                    ok = False
                                    reasons.append(f"wrong_type:{k}:{type(actual).__name__}!={tname}")
                        current_span.set_attribute('validation.passed', bool(ok))
                        if not ok and reasons:
                            current_span.add_event('validation.failed', {'reasons': ';'.join(reasons[:8])})
                except Exception:
                    # Never fail node execution due to validation hook
                    pass

            # Close span if opened
            if span_cm is not None:
                span_cm.__exit__(None, None, None)

            return updates
            
        except Exception:
            # Error capture and re-raising handled by @capture_and_raise decorator
            # Additional side effects can be added here if needed
            raise
    
    return wrapped


def _get_display_name(node_config, node_type):
    """Get display name for node"""
    # Handle agent nodes (including port-based agents)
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