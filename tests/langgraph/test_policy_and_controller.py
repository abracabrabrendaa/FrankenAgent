#!/usr/bin/env python3

from __future__ import annotations

import os
from pathlib import Path

import pytest

from core.frameworks.langgraph.core.policy_spec import FlowPolicy, Rule, HumanReq
from core.frameworks.langgraph.core.flow_controller import FlowController
from core.frameworks.langgraph.utils.policy_compiler import (
    compile_workflow_policy,
    _load_file_based_policy,
)
from core.workflows.main.utils.workflow_config import WorkflowConfig, WorkflowNode, WorkflowEdge
from typing import cast


def _mk_config(name: str = "wf", *, nodes: int = 1, with_postprocess: bool = False, with_hitl: bool = False):
    node_list = []
    for i in range(nodes):
        cfg = {"postprocess": {"always": ["notify"], "when": [{"to": "branch", "if": {"any": {"over": "state.items", "where": {">=": [{"get": "i.score"}, 1]}}}}]}} if with_postprocess else None
        hitl = {"enabled": True, "type": "review"} if with_hitl else None
        node_list.append(WorkflowNode(name=f"n{i+1}", agent={}, outputs=["out"], config={}, node_type="agent", postprocess=cfg["postprocess"] if cfg else None, hitl=hitl))
    edges = [WorkflowEdge(from_node="n1", to_node="n1")] if nodes == 1 else [WorkflowEdge(from_node="n1", to_node="n2")]
    return WorkflowConfig(name=name, nodes=node_list, edges=edges, hitl={"enabled": with_hitl} if with_hitl else None)


def test_flow_controller_precedence_order():
    # First rule matches -> request_human; second would goto
    policy = FlowPolicy(rules=[
        Rule(when=lambda s: s.get("flag") is True, request_human=HumanReq(type="review")),
        Rule(when=lambda s: s.get("flag") is True, goto=["next"]),
    ])
    fc = FlowController(policy)
    out = fc.decide({"flag": True})
    assert "request_human" in out and "goto" not in out


def test_policy_compiler_hitl_global_and_node_rules():
    cfg = _mk_config(with_hitl=True)
    policy = compile_workflow_policy(cfg)
    assert policy and policy.rules
    # Global HITL rule should be present
    fc = FlowController(policy)
    out = fc.decide({})
    assert "request_human" in out


def test_policy_compiler_postprocess_always_and_when():
    cfg = _mk_config(with_postprocess=True)
    policy = compile_workflow_policy(cfg)
    assert policy and policy.rules
    fc = FlowController(cast(FlowPolicy, policy))
    policy = compile_workflow_policy(cfg)
    assert policy and policy.rules
    fc = FlowController(cast(FlowPolicy, policy))
    # always branch
    state = {"__current_node__": "n1"}
    out = fc.decide(state)
    assert out.get("goto") == ["notify"]
    # when branch
    state2 = {"__current_node__": "n1", "items": [{"score": 1}]}
    out2 = fc.decide(state2)
    assert out2.get("goto") in (["notify"], ["branch"])  # either rule can match; both valid


def test_hitl_over_router_precedence_when_both_match():
    # Compile with both HITL enabled and postprocess always
    cfg = _mk_config(with_postprocess=True, with_hitl=True)
    policy = compile_workflow_policy(cfg)
    fc = FlowController(cast(FlowPolicy, policy))
    out = fc.decide({"__current_node__": "n1"})
    # With no QA rules embedded, HITL (from config) precedes router
    assert "request_human" in out

# QA/iteration precedence should be covered by YAML policy tests or workflow-specific tests


def test_file_based_yaml_policy(tmp_path: Path, monkeypatch):
    pytest.importorskip("yaml")
    base = Path("config/workflows")
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    base.mkdir(parents=True, exist_ok=True)
    wf_name = "wf_yaml"
    policy_path = base / f"{wf_name}.policy.yaml"
    policy_path.write_text("""
rules:
  - when: "state.stage == 'review'"
    request_human:
      type: "review"
  - when: "state.stage == 'done'"
    stop:
      reason: "complete"
""".strip(), encoding="utf-8")
    pol = _load_file_based_policy(wf_name)
    assert pol is not None and len(pol.rules) == 2
    fc = FlowController(cast(FlowPolicy, pol))
    assert fc.decide({"stage": "review"}).get("request_human") is not None
    assert fc.decide({"stage": "done"}).get("stop", {}).get("reason") == "complete"


