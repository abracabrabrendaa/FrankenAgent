from typing import Dict, Any, Optional

def get_runtime_hitl_config(node_name: str, state: Dict[str, Any], config: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Get HITL configuration for a specific node at runtime.
    This function retrieves the HITL settings from the thread registry if available,
    otherwise falls back to the node_cfg.
    """
    # Try to get thread_id from config or state
    thread_id = None
    if config and hasattr(config, "get"):
        thread_id = config.get("configurable", {}).get("thread_id")
    if not thread_id:
        thread_id = state.get("thread_id")
    
    # Resolve workflow config via WorkflowConfig.get_hitl_config ONLY
    inherited_cfg: Dict[str, Any] = {}
    if thread_id:
        try:
            from core.tools.runtime.thread_registry import resolve
            workflow_config = resolve(thread_id, "workflow_config")
            if hasattr(workflow_config, "get_hitl_config"):
                # Pass state to get_hitl_config
                return dict(workflow_config.get_hitl_config(node_name, state) or {})
        except Exception as e:
            from core.tools.logging.core.manager import get_logger
            get_logger().emit("debug", message=f"HITL config resolution failed for {node_name}: {e}",
                     category="hitl_wrapper", node_name=node_name, thread_id=thread_id, error=str(e))
    
    # Otherwise HITL is off for this node.
    return {"enabled": False, "mode": "post", "artifact_key": "output"}
