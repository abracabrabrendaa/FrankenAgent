# policy_edges.py
from typing import Dict, Any, List, Callable, Union
from langgraph.graph import StateGraph, END
from core.frameworks.langgraph.core.graph.policy_spec import FlowPolicy, Rule
from core.tools.logging.core.manager import get_logger

Dest = Union[str, object]  # str node name or END sentinel

def compile_policy_edges(graph: StateGraph, policy: FlowPolicy, nodes: List[Any]) -> None:
    if not policy or not policy.rules or not nodes:
        return

    names = {n.name for n in nodes}

    # Group rules by node (explicit node scoping only)
    by_node: Dict[str, List[Rule]] = {}
    for r in policy.rules:
        node_name = _extract_node_name(r.when)
        if node_name and node_name in names:
            by_node.setdefault(node_name, []).append(r)

    if not by_node:
        get_logger().emit("debug", message="policy_edges: no node-scoped rules; nothing to compile")
        return

    for node_name, rules in by_node.items():
        # Precompile (predicate -> destination) pairs
        cases: List[tuple[Callable[[dict], bool], Dest]] = []
        for r in rules:
            pred = _compile_when(r.when, node_name)
            if r.stop:
                dest: Dest = END
            elif r.goto:
                tgt = r.goto[0] if isinstance(r.goto, list) else r.goto
                dest = END if tgt == "finalize" else tgt
            else:
                # ignore request_human here; HITL should be its own node
                continue
            cases.append((pred, dest))

        if not cases:
            continue

        def decision_switch(state: Dict[str, Any]) -> Dest | None:
            # first match wins; return the actual destination
            for p, d in cases:
                try:
                    if p(state):
                        return d
                except Exception:
                    # predicate failure -> ignore and continue
                    pass
            return None  # fall through to static edges if no match

        # IMPORTANT: use the 2-arg form; no path_map needed
        graph.add_conditional_edges(node_name, decision_switch)
        get_logger().emit("debug", message=f"policy_edges: compiled {len(cases)} rules for node {node_name}")

def _extract_node_name(when_spec: Any) -> str | None:
    if isinstance(when_spec, dict):
        n = when_spec.get("node")
        return str(n) if n else None
    return None

def _compile_when(when_spec: Any, node_name: str) -> Callable[[dict], bool]:
    if callable(when_spec):
        return lambda s: bool(when_spec(s))
    if isinstance(when_spec, str):
        return _compile_expr(when_spec, node_name)
    if isinstance(when_spec, dict):
        # support {node:"hitl", expr_all:[...]} | {expr_any:[...]} | {expr:"..."}
        expr_all = when_spec.get("expr_all")
        expr_any = when_spec.get("expr_any")
        expr     = when_spec.get("expr")
        if expr_all:
            preds = [_compile_expr(e, node_name) for e in expr_all]
            return lambda s: all(p(s) for p in preds)
        if expr_any:
            preds = [_compile_expr(e, node_name) for e in expr_any]
            return lambda s: any(p(s) for p in preds)
        if expr:
            p = _compile_expr(expr, node_name)
            return lambda s: p(s)
        # node-only -> always true for that node
        return lambda s: True
    return lambda s: False

def _compile_expr(expr: str, node_name: str) -> Callable[[dict], bool]:
    code = compile(expr, "<policy>", "eval")
    allowed: Dict[str, Any] = {}
    def _p(state: dict) -> bool:
        # Create a state object that supports both dict access and attribute access
        class StateProxy:
            def __init__(self, data):
                self._data = data
            def __getattr__(self, name):
                return self._data.get(name)
            def __getitem__(self, name):
                return self._data.get(name)
        
        env = {"state": StateProxy(state), "node": node_name}
        return bool(eval(code, {"__builtins__": allowed}, env))
    return _p
