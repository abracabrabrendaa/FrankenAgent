from typing import Optional, Union, List, Any
from langgraph.graph import StateGraph, END
from core.workflows.main.utils.workflow_config import WorkflowConfig
from core.frameworks.langgraph.node_types.base.node_type_registry import (
    get_node_type_registry,
    register_default_node_types,
)
from core.frameworks.langgraph.utils.state_schema import build_simple_workflow_schema
from core.tools.utilities.node_wrapper import wrap_node_simple
from core.tools.logging.core.manager import get_logger
from core.frameworks.langgraph.core.graph.policy_edges import compile_policy_edges
from core.frameworks.langgraph.core.graph.effects_injector import inject_policy_effects
from core.frameworks.langgraph.core.graph.tee_node import is_tee_node
from core.frameworks.langgraph.core.graph.policy_spec import FlowPolicy
from core.frameworks.langgraph.utils.policy_compiler import compile_workflow_policy
from core.frameworks.langgraph.utils.state_trace import CheckpointerProxy
from core.frameworks.langgraph.hitl.misc.compile_injector import compute_interrupt_sets


def _load_flow_policy(config: WorkflowConfig) -> FlowPolicy:
    """Compile existing router/HITL configs into a FlowPolicy (minimal, optional).
    Backward compatible: returns empty policy if nothing is provided.
    """
    try:
        compiled = compile_workflow_policy(config)
        if compiled and compiled.rules:
            return compiled
        policy_data = getattr(config, "policy", None)
        if isinstance(policy_data, FlowPolicy):
            return policy_data
        return FlowPolicy(rules=[])
    except Exception:
        return FlowPolicy(rules=[])

def build_graph(
    config: WorkflowConfig,
    checkpointer=None,
    interrupt_before: Optional[Union[str, List[str]]] = None,
    interrupt_after: Optional[Union[str, List[str]]] = None,
):
    """
    LangGraph-native graph builder:
      - Nodes are pure functions
      - Static edges from config
      - Conditional edges compiled from policy/router config (compile-time)
      - No runtime routing controllers
      - No state pollution or routing latches
    """
    # (optional) rewrite config for tees BEFORE materializing nodes/edges
    with open("testing", "a", encoding="utf-8") as f:
        f.write("GRAPH BUILDER: About to inject effects...\n")
    try:
        inject_policy_effects(config)
        with open("testing", "a", encoding="utf-8") as f:
            f.write("GRAPH BUILDER: Effects injection completed successfully\n")
        get_logger().emit("debug", message=" Effects injection completed")
    except Exception as e:
        with open("testing", "a", encoding="utf-8") as f:
            f.write(f"GRAPH BUILDER: Effects injection failed: {e}\n")
        get_logger().emit("debug", message=f"Effects injection failed: {e}")

    nodes = list(config.iter_nodes())
    edges = list(config.iter_edges())
    if not nodes:
        raise ValueError("Workflow has no nodes.")

    get_logger().emit("debug", message=f" build_graph: nodes={len(nodes)}, edges={len(edges)}")

    register_default_node_types()
    registry = get_node_type_registry()
    # Use Any for state_schema to avoid type conflicts with LangGraph
    state_schema: Any = build_simple_workflow_schema(config)

    g = StateGraph(state_schema=state_schema)

    # Load policy for conditional edge compilation (compile-time only)
    policy: FlowPolicy = _load_flow_policy(config)

    # 1) Add concrete nodes (pure functions, no wrappers)
    for n in nodes:
        if is_tee_node(n.name):
            # Register tee nodes with config passed to function
            tee_cfg_ref = getattr(n, "config", None) or {}
            async def _tee_runner(state, config=None, runtime=None, _cfg=tee_cfg_ref):
                from core.frameworks.langgraph.core.graph.tee_node import tee_node
                return await tee_node(state, _cfg)
            g.add_node(n.name, _tee_runner)
            continue
            
        node_fn = registry.create_node_function(n)
        wrapped = wrap_node_simple(n, node_fn)
        
        # Get node config to pass to function
        node_cfg = getattr(n, "config", None) or {}
        
        # Wrap node function to pass config
        async def _runner(state, config=None, runtime=None, _wrapped=wrapped, _cfg=node_cfg):
            return await _wrapped(state, _cfg, runtime)
        
        g.add_node(n.name, _runner)
    
    g.set_entry_point(nodes[0].name)

    # 2) Wire declared static edges from config
    for e in edges:
        g.add_edge(e.from_node, e.to_node)

    # 3) Add conditional edges compiled from policy/router config (compile-time)
    if policy and policy.rules:
        compile_policy_edges(g, policy, nodes)

    # 4) Ensure termination if nothing else will end it
    if not edges:
        g.add_edge(nodes[-1].name, END)

    compile_kwargs = {}
    if checkpointer is not None:
        compile_kwargs["checkpointer"] = checkpointer
    if interrupt_before:
        compile_kwargs["interrupt_before"] = interrupt_before
    if interrupt_after:
        compile_kwargs["interrupt_after"] = interrupt_after

    # Auto-compute interrupt sets from HITL config
    try:
        mock_workflow_cfg = {"nodes": [{"name": n.name, "hitl": n.hitl} for n in nodes]}
        
        get_logger().emit("debug", message=f"MOCK_WORKFLOW_CONFIG: {mock_workflow_cfg}",
                  category="graph_builder", mock_config=mock_workflow_cfg)
        
        auto_before, auto_after = compute_interrupt_sets(mock_workflow_cfg)
        
        manual_before = [interrupt_before] if isinstance(interrupt_before, str) else (interrupt_before or [])
        manual_after = [interrupt_after] if isinstance(interrupt_after, str) else (interrupt_after or [])
        
        final_interrupt_before = list(set(manual_before + auto_before))
        final_interrupt_after = manual_after  # Only use manual, skip auto-computed
        
        if final_interrupt_before:
            compile_kwargs["interrupt_before"] = final_interrupt_before
        if final_interrupt_after:
            compile_kwargs["interrupt_after"] = final_interrupt_after
            
        if auto_before or auto_after:
            get_logger().emit("debug", message=f"AUTO_INTERRUPTS: before={auto_before}, after={auto_after}",
                      category="graph_builder", 
                      auto_before=auto_before, auto_after=auto_after,
                      final_before=final_interrupt_before, final_after=final_interrupt_after)
                      
    except Exception as e:
        get_logger().emit("debug", message=f"Auto-interrupt injection failed: {e}, using manual only",
                  category="graph_builder", error=str(e))

    # Optionally wrap the checkpointer to record persistence operations
    try:
        import os
        if checkpointer is not None and os.environ.get("ENABLE_STATE_TRACE", "false").lower() == "true":
            def _rid_getter() -> str:
                return ""
            compile_kwargs["checkpointer"] = CheckpointerProxy(checkpointer, run_id_getter=_rid_getter)
    except Exception:
        pass

    app = g.compile(**compile_kwargs)
    return app



