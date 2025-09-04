#!/usr/bin/env python3
"""
Router Node Type Plugin
- Mode A (legacy): evaluate simple "conditions" and return Command(goto=...)
- Mode B (decision): config-driven HITL-style router with iteration bump and latch clear
"""

from __future__ import annotations
import operator
from typing import Mapping, Dict, Any, List, Union, Sequence

from langgraph.types import Command, Send
from langgraph.graph import END
from core.workflows.main.utils.workflow_config import WorkflowNode
from core.frameworks.langgraph.node_types.base.node_type_registry import NodeTypePlugin

class RouterNodePlugin(NodeTypePlugin):
    @property
    def name(self) -> str:
        return "router"

    # -------- helpers (pure) --------
    def _get_nested(self, obj: Mapping[str, Any], path: str) -> Any:
        cur: Any = obj
        for key in path.split("."):
            if not isinstance(cur, Mapping):
                return None
            cur = cur.get(key)
            if cur is None:
                return None
        return cur

    def _evaluate_condition(self, condition: Dict[str, Any], state: Mapping[str, Any]) -> bool:
        """
        Supported condition forms:
          - {"type": "field_check", "if": {"foo.bar": {"value": 5, "op": "gte"}}}
          - {"type": "iteration_check", "max_iterations": 5, "iteration_field": "iteration_count"}
        """
        cond_type = condition.get("type", "field_check")

        if cond_type == "field_check":
            ops = {
                "equals": operator.eq,
                "not_equals": operator.ne,
                "lt": operator.lt,
                "lte": operator.le,
                "gt": operator.gt,
                "gte": operator.ge,
            }
            checks: Mapping[str, Any] = condition.get("if", {})
            for field, expected in checks.items():
                actual = self._get_nested(state, field)
                if isinstance(expected, dict) and "value" in expected:
                    op = ops.get(expected.get("op", "equals"), operator.eq)
                    if not op(actual, expected["value"]):
                        return False
                else:
                    if actual != expected:
                        return False
            return True

        if cond_type == "iteration_check":
            max_iter = int(condition.get("max_iterations", 5))
            iter_field = condition.get("iteration_field", "iteration_count")
            current = int(self._get_nested(state, iter_field) or 0)
            return current >= max_iter

        return False

    # -------- decision-mode helpers --------
    def _clear_keys(self, state: Mapping[str, Any], keys: Sequence[str]) -> Dict[str, Any]:
        out = dict(state)
        for k in keys:
            out.pop(k, None)
        return out

    # -------- factory --------
    def create_node_function(self, node_config: WorkflowNode) -> Any:
        """
        node_config.config schema (example):
        {
          "conditions": [
            {"type": "field_check",
             "if": {"qa_result.verdict": {"value": "pass", "op": "equals"}},
             "goto": "publish_node"}
          ],
          "default_goto": "end_node",           # optional
          "max_fanout": 8                       # optional
        }

        For parallel fan-out: set "goto" to a list of node names.
        """
        cfg: Dict[str, Any] = getattr(node_config, "config", {}) or {}

        # Detect decision-mode if any of these keys are present
        decision_mode = any(k in cfg for k in (
            "decision_field", "map", "refine"
        ))

        if decision_mode:
            # --- Mode B: config-driven decision router ---
            decision_field: str = cfg.get("decision_field", "user_decision")
            iter_field: str = cfg.get("iteration_field", "iteration_count")
            default_target: str = cfg.get("default_goto", "finalize")
            max_iters: int = int(cfg.get("max_iterations", 5))
            clear_latch: bool = bool(cfg.get("clear_latch", True))
            cfg.get("latch_keys", (
                "user_decision", "hitl_response", "_hitl_seen", "_hitl_completed"
            ))

            map_decisions: Dict[str, str] = dict(cfg.get("map", {}))
            refine_cfg: Dict[str, Any] = dict(cfg.get("refine", {}))
            refine_value: str = refine_cfg.get("value", "REFINE")
            inc_by: int = int(refine_cfg.get("increment_by", 1))
            goto_under_cap: str = refine_cfg.get("goto_under_cap", "designer")
            goto_at_cap: str = refine_cfg.get("goto_at_or_over_cap", "finalize")

            extra_update: Dict[str, Any] = dict(cfg.get("extra_update", {}))

            async def router(state: Any, config=None, runtime=None) -> Command:
                decision = state.get(decision_field)
                try:
                    iters = int(state.get(iter_field, 0))
                except Exception:
                    iters = 0

                def _final(update: Dict[str, Any], goto: str) -> Command:
                    merged = {**update, **extra_update} if extra_update else update
                    print(f"[router_decision] node={node_config.name} decision={decision} goto={goto} update_keys={list(merged.keys())}")
                    return Command(goto=goto, update=merged)

                if decision is None:
                    updates_none: Dict[str, Any] = {}
                    if clear_latch:
                        updates_none[decision_field] = ""
                    # do not seal HITL here; allow proper prompting if needed
                    return _final(updates_none, END)

                # Direct map first
                if isinstance(decision, str) and decision in map_decisions:
                    target = map_decisions[decision]
                    print(f"[router_mapped_decision] node={node_config.name} decision={decision} target={target}")
                    updates_map: Dict[str, Any] = {}
                    if clear_latch:
                        updates_map[decision_field] = ""
                    # seal HITL only for terminal decisions like APPROVE/EXIT
                    updates_map["_hitl_completed"] = True
                    goto_target = END if target == "finalize" else target
                    return _final(updates_map, goto_target)

                # Refine branch
                if decision == refine_value:
                    original_iters = iters
                    new_iters = original_iters + inc_by
                    # Accumulate refinement notes into a running history
                    current_note = (state.get("refinement_notes") or "").strip()
                    prev_history = state.get("refinement_history") or []
                    if not isinstance(prev_history, list):
                        prev_history = []
                    new_history = list(prev_history)
                    if current_note:
                        new_history.append(current_note)

                    # Build update with incremented iteration and aggregated notes
                    aggregated_notes = "\n\n---\n\n".join(new_history) if new_history else ""
                    tmp_update: Dict[str, Any] = {
                        iter_field: new_iters,
                        "refinement_history": new_history,
                        "refinement_notes": aggregated_notes,
                    }
                    if clear_latch:
                        tmp_update[decision_field] = ""
                    # do NOT seal HITL on REFINE; we want the next qa_hitl to prompt again
                    # Route based on pre-increment value (remain under cap until reaching it)
                    goto = goto_under_cap if original_iters < max_iters else goto_at_cap
                    goto = END if goto == "finalize" else goto
                    print(
                        f"[router_refine] node={node_config.name} original_iters={original_iters} "
                        f"new_iters={new_iters} notes_count={len(new_history)} notes_len={len(aggregated_notes)} goto={goto}"
                    )
                    return _final(tmp_update, goto)

                # Fallback
                updates_fallback: Dict[str, Any] = {}
                if clear_latch:
                    updates_fallback[decision_field] = ""
                # don't seal on fallback; allow HITL if needed downstream
                goto_default = END if default_target == "finalize" else default_target
                return _final(updates_fallback, goto_default)

            router.__name__ = f"router_{node_config.name}"
            return router

        # --- Mode A: legacy conditions router ---
        conditions: List[Dict[str, Any]] = list(cfg.get("conditions", []))
        default_goto: Union[str, List[str], None] = cfg.get("default_goto")
        max_fanout: int = int(cfg.get("max_fanout", 8))

        async def router(state: Any, config=None, runtime=None) -> Command:
            # Evaluate conditions in order; first match wins
            for cond in conditions:
                if self._evaluate_condition(cond, state):
                    target = cond.get("goto")
                    if isinstance(target, str):
                        return Command(goto=target)
                    if isinstance(target, list):
                        sends = [Send(t, {}) for t in target]
                        if len(sends) > max_fanout:
                            return Command()  # fail-closed
                        return Command(goto=sends)
                    # malformed rule -> ignore and continue

            # Default
            if isinstance(default_goto, str):
                return Command(goto=default_goto)
            if isinstance(default_goto, list) and default_goto:
                sends = [Send(t, {}) for t in default_goto]
                if len(sends) > max_fanout:
                    return Command()
                return Command(goto=sends)

            return Command()  # no-op / END via external edge

        router.__name__ = f"router_{node_config.name}"
        return router 