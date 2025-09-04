#!/usr/bin/env python3
from typing import Dict, Any, List, Callable, cast, Tuple
from core.workflows.main.utils.workflow_config import WorkflowConfig, WorkflowNode, WorkflowEdge
from core.tools.logging.core.manager import get_logger

# ---- Predicates --------------------------------------------------------------

def _compile_pred(when) -> Callable[[Dict[str, Any]], bool]:
    """
    Compile a rule predicate into a callable(state)->bool.
    Supported 'when' forms:
      - callable(state) -> bool
      - {"node": "<name>", "expr": "<python-bool-expr using state keys>"}
      - "<python-bool-expr using state keys>"
    """
    if callable(when):
        return cast(Callable[[Dict[str, Any]], bool], when)

    def _safe_eval(expr: str, state: Dict[str, Any]) -> bool:
        # expose only primitive scalars to avoid surprises; no builtins
        env = {k: v for k, v in state.items() if isinstance(v, (int, float, bool, str))}
        try:
            return bool(eval(expr, {"__builtins__": {}}, env))
        except Exception:
            return False

    if isinstance(when, dict):
        node = when.get("node")
        expr = when.get("expr") or "False"
        def _pred(state: Dict[str, Any]) -> bool:
            if node and state.get("__current_node__") != node:
                return False
            return _safe_eval(expr, state)
        return _pred

    if isinstance(when, str):
        expr = when
        return lambda state: _safe_eval(expr, state)

    return lambda _state: False

# ---- Effects extraction ------------------------------------------------------

def _validate_effects(effects: Any) -> bool:
    if not isinstance(effects, list):
        return False
    for e in effects:
        if not isinstance(e, dict): return False
        if not isinstance(e.get("to"), str) or not e["to"]: return False
        if e.get("payload") is not None and not isinstance(e["payload"], dict): return False
    return True

def _rules_for_node(policy, node_name: str) -> List[Dict[str, Any]]:
    """Return compiled rules for this node (predicate + to + payload_template)."""
    out: List[Dict[str, Any]] = []
    if not policy or not getattr(policy, "rules", None):
        return out

    for rule in policy.rules:
        effs = getattr(rule, "effects", None)
        if not effs:
            continue

        # optional per-node scoping
        when = getattr(rule, "when", None)
        if isinstance(when, dict) and when.get("node") and when["node"] != node_name:
            continue

        pred = _compile_pred(when)
        if not _validate_effects(effs):
            continue

        for eff in effs:
            out.append({
                "predicate": pred,
                "to": eff["to"],
                "payload_template": eff.get("payload") or {}
            })
    return out

def _node_inline_effects(node: Any) -> List[Dict[str, Any]]:
    """Optional inline effects from node.config/policy; they always execute."""
    effects = None
    if hasattr(node, "effects"):
        effects = node.effects
    if effects is None and hasattr(node, "config") and isinstance(node.config, dict):
        effects = node.config.get("effects") or (node.config.get("policy", {}) or {}).get("effects")

    if effects is None:
        return []
    if isinstance(effects, dict):
        effects = [effects]
    if not _validate_effects(effects):
        return []
    # wrap as 'always true' predicates
    return [{"predicate": (lambda _s: True), "to": e["to"], "payload_template": e.get("payload") or {}} for e in effects]

def _successor_of(node_name: str, edges: List[Any]) -> str | None:
    for e in edges:
        if getattr(e, "from_node", "") == node_name:
            return getattr(e, "to_node", None)
    return None

# ---- Public entry ------------------------------------------------------------

def inject_policy_effects(config: WorkflowConfig) -> None:
    """Insert one tee per node-with-effects and rewire producer→tee→successor."""
    try:
        from core.frameworks.langgraph.utils.policy_compiler import compile_workflow_policy
        policy = compile_workflow_policy(config)

        nodes = list(config.iter_nodes())
        edges = list(config.iter_edges())

        tee_specs: List[Tuple[str, str, List[Dict[str, Any]], str | None]] = []
        for node in nodes:
            name = getattr(node, "name", "")
            if not name:
                continue

            compiled = _rules_for_node(policy, name)
            inline = _node_inline_effects(node)
            rules = compiled + inline
            if not rules:
                continue

            tee_name = f"__tee__{name}"
            next_target = _successor_of(name, edges)
            tee_specs.append((name, tee_name, rules, next_target))

        if not tee_specs:
            return

        # Rebuild edges: drop producer→successor for producers with tees
        producers = {p for (p, _, _, _) in tee_specs}
        new_edges: List[Any] = [e for e in edges if getattr(e, "from_node", "") not in producers]

        # Add producer→tee and tee→successor
        edge_cls = type(edges[0]) if edges else WorkflowEdge
        for (producer, tee_name, _, succ) in tee_specs:
            new_edges.append(edge_cls(from_node=producer, to_node=tee_name))
            if succ:
                new_edges.append(edge_cls(from_node=tee_name, to_node=succ))
        config.edges = new_edges

        # Add tee nodes
        for (_producer, tee_name, rules, _succ) in tee_specs:
            if config.nodes is None:
                config.nodes = []
            config.nodes.append(WorkflowNode(
                name=tee_name,
                node_type="tee",
                inputs=[],
                outputs=[],
                config={"rules": rules}  # runtime-only, evaluated by tee
            ))

        get_logger().emit("debug", message=f"Injected {len(tee_specs)} tee nodes")

    except Exception as e:
        get_logger().emit("error", message=f"Effects injection failed: {e}")
