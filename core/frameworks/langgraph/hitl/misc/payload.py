from typing import Dict, Any, Optional

def build_hitl_payload(node_name: str, hitl_config: Dict[str, Any], state: Dict[str, Any], mode: str, result: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Build the HITL payload for the interrupt call."""
    
    menu_cfg = hitl_config.get('menu_config') or {}

    # Resolve options/descriptions via indirection if specified
    options = None
    if menu_cfg.get("options_from"):
        options = state.get(menu_cfg["options_from"])
    if not options:
        options = menu_cfg.get("options")

    descriptions = None
    if menu_cfg.get("descriptions_from"):
        descriptions = state.get(menu_cfg["descriptions_from"], {})
    if descriptions is None:
        descriptions = menu_cfg.get("descriptions", {})

    payload = {
        "type": "hitl_review",
        "node_name": node_name,
        "mode": mode,
        "title": hitl_config.get('title', f'Review Required: {node_name}'),
        "prompt": hitl_config.get('prompt') or hitl_config.get('title') or f'Review Required: {node_name}',
        "menu": menu_cfg,
        # Flattened fields to survive state merge
        "options": options,
        "descriptions": descriptions,
        # Also include preserved state copies in payload for UI fallback after pruning
        "menu_options": options,
        "menu_descriptions": descriptions,
        "context": {
            "goal": state.get("goal", ""),
            "workflow_name": state.get("workflow_name", "unknown"),
            "iteration_count": state.get("iteration_count", 0),
        }
    }

    if mode == "post" and result:
        # Add the result for post-mode review
        artifact_key = hitl_config.get('artifact_key', 'output')
        payload["artifact"] = {
            "key": artifact_key,
            "content": result.get(artifact_key, result),
            "full_result": result
        }
    
    # Add any custom schema requirements
    if hitl_config.get('schema'):
        payload["schema"] = hitl_config['schema']
    
    return payload
