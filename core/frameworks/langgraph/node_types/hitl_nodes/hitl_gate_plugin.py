from typing import Callable
from core.frameworks.langgraph.node_types.base.node_type_registry import NodeTypePlugin
from core.frameworks.langgraph.hitl.gate_node import hitl_gate_factory

class HitlGatePlugin(NodeTypePlugin):
    """
    New production-ready HITL gate plugin.
    Replaces or complements existing hitl_v2 plugin.
    """
    @property
    def name(self) -> str:
        return "hitl_gate"

    def create_node_function(self, node_config) -> Callable:
        # Extract config from your existing workflow format
        config = node_config.config or {}
        hitl_config = getattr(node_config, 'hitl', {}) or config.get('hitl', {})
        
        node_func = hitl_gate_factory(
            gate_id=node_config.name,
            prompt=hitl_config.get("prompt", f"Review {node_config.name}"),
            menu=hitl_config.get("menu_options", ["APPROVE", "REFINE", "EXIT"]),
            fields=hitl_config.get("fields", ["refinement_notes"])
        )
        
        if not callable(node_func):
            raise ValueError(f"hitl_gate_factory must return a callable, got {type(node_func)}")
        
        return node_func
