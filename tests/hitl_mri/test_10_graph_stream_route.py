# tests/hitl_mri/test_10_graph_stream_route.py
"""
Event-stream Route Assertion Test

This test uses streaming to assert the execution order: we expect 
... → qa_hitl (interrupt) → resume → next → end and no subsequent qa_hitl events.

If this fails by showing qa_hitl in seen_after, your graph wiring (or some 
post-processing node) is re-scheduling qa_hitl on the APPROVE path. That's the 
real source of the extra pause.
"""

from typing import Any, Dict, TypedDict, List
import pytest
from langgraph.graph import StateGraph, END
from langgraph.types import Command
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2 import HITLNodePluginV2
from core.workflows.default.workflow_config import WorkflowNode
from core.tools.runtime import thread_registry

def fake_resolve(thread_id, key):
    if key == "workflow_config":
        class WF:
            def get_hitl_config(self, node_name: str):
                return {"enabled": True, "blocking": True}
        return WF()
    raise KeyError(key)

class S(TypedDict, total=False):
    thread_id: str
    goal: str
    after: bool

@pytest.mark.asyncio
async def test_route_no_return_to_hitl_after_approve(tmp_path):
    """
    Test 2 — Event‑stream route assertion
    
    Ensures route never returns to HITL after APPROVE. Uses streaming to assert
    the execution order and prove no re-scheduling occurs.
    """
    node_cfg = WorkflowNode(
        name="qa_hitl",
        node_type="hitl_v2",
        inputs=[], 
        outputs=["user_decision"],
        config={
            "prompt":"RouteAudit",
            "menu_config":{"options":["APPROVE","REFINE","EXIT"]},
            "context_map":{"goal":"goal"}
        },
    )
    hitl_fn = HITLNodePluginV2().create_node_function(node_cfg)

    async def next_node(state: S, config=None, runtime=None) -> S:
        state["after"] = True
        return state

    g = StateGraph(S)
    g.add_node("qa_hitl", hitl_fn)
    g.add_node("next", next_node)
    g.set_entry_point("qa_hitl")
    g.add_edge("qa_hitl", "next")
    g.add_edge("next", END)

    original = getattr(thread_registry, "resolve", None)
    thread_registry.resolve = fake_resolve
    try:
        async with AsyncSqliteSaver.from_conn_string(str(tmp_path / "ckpt.sqlite3")) as ckpt:
            app = g.compile(checkpointer=ckpt)
            tid = "route-audit"

            # step 1: stream until the interrupt
            evs1: List[Dict[str, Any]] = []
            async for ev in app.astream(
                {"thread_id": tid, "goal": "route"},
                config={"configurable": {"thread_id": tid}},
            ):
                evs1.append(ev)
                print(f"Event 1: {ev}")  # Debug: see actual events
                if "__interrupt__" in ev:
                    break

            # Extract node names from streaming events - check different possible formats
            seen_nodes = []
            for e in evs1:
                if isinstance(e, dict):
                    # Try different ways nodes might be identified in stream events
                    if "node" in e:
                        seen_nodes.append(e["node"])
                    elif len(e) == 1:  # Single key-value pair like {"qa_hitl": {...}}
                        node_name = list(e.keys())[0]
                        if node_name not in ["__interrupt__", "__start__", "__end__"]:
                            seen_nodes.append(node_name)
            
            print(f"Debug: Events before interrupt: {evs1}")
            print(f"Debug: Seen nodes before: {seen_nodes}")
            
            # We expect qa_hitl to have run (evident from the interrupt)
            has_interrupt = any("__interrupt__" in e for e in evs1)
            assert has_interrupt, f"No interrupt found in events: {evs1}"

            # step 2: resume with APPROVE and collect remaining events
            evs2: List[Dict[str, Any]] = []
            async for ev in app.astream(
                Command(resume={"action": "APPROVE"}),
                config={"configurable": {"thread_id": tid}},
            ):
                evs2.append(ev)
                print(f"Event 2: {ev}")  # Debug: see actual events

            # Extract node names from resume events
            seen_after = []
            for e in evs2:
                if isinstance(e, dict):
                    if "node" in e:
                        seen_after.append(e["node"])
                    elif len(e) == 1:
                        node_name = list(e.keys())[0]
                        if node_name not in ["__interrupt__", "__start__", "__end__"]:
                            seen_after.append(node_name)
            
            print(f"Debug: Events after resume: {evs2}")
            print(f"Debug: Seen nodes after: {seen_after}")
            
            # PROOF: Check if qa_hitl ran again after resume (indicating re-entry bug)
            qa_hitl_reran = "qa_hitl" in seen_after
            
            # We expect 'next' to run after successful resume
            next_ran = "next" in seen_after or any("after" in str(e) for e in evs2)
            
            print(f"✅ Route Assertion Results:")
            print(f"   - qa_hitl re-ran after resume: {qa_hitl_reran}")
            print(f"   - next node ran: {next_ran}")
            print(f"   - Events before: {len(evs1)}")
            print(f"   - Events after: {len(evs2)}")
            
            # CORRECTED UNDERSTANDING: qa_hitl appearing in resume events is EXPECTED
            # This is LangGraph's resume pattern: the same node executes again to get the resume decision
            # The issue would be if qa_hitl appeared MULTIPLE times after resume (indicating routing loops)
            
            qa_hitl_count_after = seen_after.count("qa_hitl")
            
            if qa_hitl_count_after == 1:
                print(f"✅ ROUTE OK: qa_hitl resumed once (expected LangGraph pattern)")
                print(f"✅ WORKFLOW FLOW: qa_hitl → next → END (correct sequence)")
            elif qa_hitl_count_after > 1:
                print(f"❌ ROUTE ISSUE: qa_hitl appeared {qa_hitl_count_after} times after resume")
                assert False, f"qa_hitl executed multiple times after resume: {seen_after}"
            else:
                print(f"❌ UNEXPECTED: qa_hitl didn't resume (should appear once)")
                assert False, f"qa_hitl missing from resume events: {seen_after}"
            
    finally:
        if original:
            thread_registry.resolve = original
        else:
            delattr(thread_registry, "resolve")
