"""
Simple HITL test without conditional edges to verify the fix works
"""

import pytest
from typing import TypedDict, NotRequired, Dict, Any
from langgraph.graph import StateGraph, END
from langgraph.types import Command
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2 import HITLNodePluginV2
from core.workflows.default.workflow_config import WorkflowNode
from core.tools.runtime import thread_registry


class SimpleState(TypedDict, total=False):
    goal: str
    thread_id: str
    user_decision: NotRequired[str]
    after_hitl: NotRequired[bool]


def fake_resolve(thread_id, key):
    """Mock thread registry resolver"""
    if key == "workflow_config":
        class WF:
            def get_hitl_config(self, node_name: str):
                return {"enabled": True, "blocking": True}
        return WF()
    raise KeyError(key)


@pytest.mark.asyncio
async def test_simple_hitl_without_conditional_edges(tmp_path):
    """
    Test HITL node in a simple graph without conditional edges
    
    This verifies that our HITL fix works correctly when not complicated by
    conditional edge routing loops.
    """
    # Force workflow-level HITL on
    original = getattr(thread_registry, 'resolve', None)
    thread_registry.resolve = fake_resolve
    
    try:
        # Create HITL plugin node
        node_cfg = WorkflowNode(
            name="simple_hitl",
            node_type="hitl_v2", 
            inputs=[],
            outputs=["user_decision"],
            config={
                "prompt": "Simple HITL test",
                "menu_config": {"options": ["APPROVE", "REJECT"]},
            }
        )
        
        plugin = HITLNodePluginV2()
        hitl_fn = plugin.create_node_function(node_cfg)
        
        # Simple next node
        async def after_hitl_node(state, config=None, runtime=None):
            print(f"🔍 After HITL node executing with user_decision: {state.get('user_decision')}")
            return {"after_hitl": True}
        
        # Build simple linear graph: hitl → after_hitl → END
        g = StateGraph(SimpleState)
        g.add_node("simple_hitl", hitl_fn)
        g.add_node("after_hitl", after_hitl_node)
        g.set_entry_point("simple_hitl")
        g.add_edge("simple_hitl", "after_hitl")
        g.add_edge("after_hitl", END)
        
        checkpoint_path = tmp_path / "simple_hitl.sqlite3"
        
        async with AsyncSqliteSaver.from_conn_string(str(checkpoint_path)) as ckpt:
            app = g.compile(checkpointer=ckpt)
            tid = "simple-hitl-test"
            
            # First invoke should pause at HITL
            print("🔍 Starting simple HITL workflow...")
            first = await app.ainvoke(
                {"goal": "Test simple HITL", "thread_id": tid},
                config={"configurable": {"thread_id": tid}}
            )
            
            # Verify we got an interrupt result
            assert "__interrupt__" in first, f"Expected __interrupt__, got: {first}"
            interrupt_data = first["__interrupt__"][0]
            assert interrupt_data.value["type"] == "hitl_review", "Expected hitl_review type"
            print("✅ Simple HITL correctly paused")
            
            # Resume with Command(resume={"action":"APPROVE"})
            print("🔍 Resuming simple HITL workflow...")
            out = await app.ainvoke(
                Command(resume={"action": "APPROVE"}),
                config={"configurable": {"thread_id": tid}}
            )
            
            # Verify workflow completed successfully
            assert "__interrupt__" not in out, f"Should not pause again, got: {out}"
            assert out.get("after_hitl") is True, "After HITL node should have executed"
            assert "user_decision" in out, "Should have user_decision in final state"
            
            print("✅ Simple HITL workflow completed successfully")
            print(f"🔍 Final state user_decision: {out.get('user_decision')}")
            print(f"🔍 Final state keys: {list(out.keys())}")
            
    finally:
        # Restore original resolver
        if original:
            thread_registry.resolve = original
        elif hasattr(thread_registry, 'resolve'):
            delattr(thread_registry, 'resolve')
