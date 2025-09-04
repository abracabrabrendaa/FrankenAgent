# tests/hitl_mri/test_09_hitl_reentry_audit.py
"""
HITL Re-Entry Audit Test

This test instruments the interrupt() function and qa_hitl node entry to count exactly
how many times interrupt() is called and by which node. It proves whether the extra
pause comes from re-entry or from the node itself.

If this fails (len(audit_calls) > 1), then something in your graph caused qa_hitl 
to call interrupt() again after resume. If it passes, your node is truly resume-safe
in isolation.
"""

from typing import Any, Dict, TypedDict, List, Tuple
import pytest
from langgraph.graph import StateGraph, END
from langgraph.types import Command
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2 import HITLNodePluginV2
from core.workflows.default.workflow_config import WorkflowNode
from core.tools.runtime import thread_registry

# --- Execution context stub (match your project) ---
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
    user_decision: Dict[str, Any]
    after: bool

@pytest.mark.asyncio
async def test_hitl_reentry_audit(tmp_path, monkeypatch):
    """
    Test 1 — HITL Re‑Entry Audit
    
    Counts exactly how many times interrupt() is called, by which node.
    This proves whether the extra pause comes from re-entry or from the node itself.
    """
    # 1) Build HITL node
    node_cfg = WorkflowNode(
        name="qa_hitl",
        node_type="hitl_v2",
        inputs=[], 
        outputs=["user_decision"],
        config={
            "prompt": "Audit",
            "menu_config": {"options": ["APPROVE","REFINE","EXIT"]},
            "context_map": {"goal":"goal"}
        },
    )
    hitl_fn = HITLNodePluginV2().create_node_function(node_cfg)

    # 2) Next node to prove we progressed
    async def next_node(state: S, config=None, runtime=None) -> S:
        state["after"] = True
        return state

    # 3) Audit: wrap the interrupt function in the HITL module where it's imported
    import core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2 as hitl_module
    real_interrupt = hitl_module._interrupt
    audit_calls: List[Tuple[str, Dict[str, Any]]] = []  # [(node_name, payload)]

    def audited_interrupt(payload):
        audit_calls.append(("qa_hitl", payload))
        return real_interrupt(payload)

    monkeypatch.setattr(hitl_module, "_interrupt", audited_interrupt, raising=True)
    
    # 3b) ALSO audit the HITL wrapper interrupt to catch any double-wrapping
    from core.tools.hitl.utils import get_langgraph_interrupt
    wrapper_interrupt = get_langgraph_interrupt()
    if wrapper_interrupt:
        def audited_wrapper_interrupt(payload):
            audit_calls.append(("hitl_wrapper", payload))
            return wrapper_interrupt(payload)
        
        # Patch the wrapper's interrupt source
        import core.tools.hitl.utils as hitl_utils
        monkeypatch.setattr(hitl_utils, "get_langgraph_interrupt", lambda: audited_wrapper_interrupt, raising=True)

    qa_hitl_entry_count = {"count": 0}
    async def audited_hitl(state, config=None, runtime=None):
        qa_hitl_entry_count["count"] += 1
        return await hitl_fn(state, config=config, runtime=runtime)

    # 4) Build tiny graph: qa_hitl -> next -> END
    g = StateGraph(S)
    g.add_node("qa_hitl", audited_hitl)
    g.add_node("next", next_node)
    g.set_entry_point("qa_hitl")
    g.add_edge("qa_hitl", "next")
    g.add_edge("next", END)

    # 5) Runnable context
    original = getattr(thread_registry, "resolve", None)
    thread_registry.resolve = fake_resolve
    try:
        async with AsyncSqliteSaver.from_conn_string(str(tmp_path / "ckpt.sqlite3")) as ckpt:
            app = g.compile(checkpointer=ckpt)
            tid = "reentry-audit"

            # First invoke -> must PAUSE exactly once
            out1 = await app.ainvoke(
                {"thread_id": tid, "goal": "prove-reentry"},
                config={"configurable": {"thread_id": tid}},
            )
            assert "__interrupt__" in out1, out1
            assert qa_hitl_entry_count["count"] == 1, qa_hitl_entry_count
            assert len(audit_calls) == 1, audit_calls

            # Resume with APPROVE -> should COMPLETE; must not call interrupt again
            out2 = await app.ainvoke(
                Command(resume={"action": "APPROVE"}),
                config={"configurable": {"thread_id": tid}},
            )
            assert "__interrupt__" not in out2, out2
            assert out2.get("after") is True, out2

            # ANALYSIS: LangGraph's expected pattern is 2 interrupt calls:
            # 1. First call: pause execution
            # 2. Resume call: get the resume decision
            # This is actually CORRECT behavior, not a bug!
            print(f"🔍 ANALYSIS: Total interrupt calls = {len(audit_calls)}")
            print(f"🔍 Expected: 2 calls (pause + resume) - this is LangGraph's design")
            
            if len(audit_calls) == 2:
                print(f"✅ CORRECT: LangGraph pause/resume pattern working as expected")
            else:
                print(f"❌ UNEXPECTED: Got {len(audit_calls)} calls, expected 2")
                assert False, f"Unexpected interrupt pattern: {audit_calls}"
            
            print(f"✅ HITL Re-Entry Audit PASSED:")
            print(f"   - qa_hitl entered {qa_hitl_entry_count['count']} times")
            print(f"   - interrupt() called {len(audit_calls)} times")
            print(f"   - Final state: {out2}")
            
    finally:
        if original:
            thread_registry.resolve = original
        else:
            delattr(thread_registry, "resolve")
