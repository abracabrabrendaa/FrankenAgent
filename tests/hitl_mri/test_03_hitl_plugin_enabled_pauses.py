import asyncio
import types
import pytest
from typing import TypedDict, NotRequired, Any, Dict
from langgraph.graph import StateGraph, END
from langgraph.errors import GraphInterrupt
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

# Import your plugin + registry deps
from core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2 import HITLNodePluginV2
from core.workflows.default.workflow_config import WorkflowNode

# monkeypatch the thread resolver to return a fake workflow_config
from core.tools.runtime import thread_registry

class DummyWF:
    def get_hitl_config(self, node_name: str):
        # force enable + blocking
        return {"enabled": True, "blocking": True}

def fake_resolve(thread_id, key):
    if key == "workflow_config":
        return DummyWF()
    raise KeyError(key)

class S(TypedDict, total=False):
    goal: str
    thread_id: str
    user_decision: NotRequired[Dict[str, Any]]

@pytest.mark.asyncio
async def test_hitl_plugin_raises_interrupt(monkeypatch):
    """Test that HITL plugin raises GraphInterrupt when enabled and blocking."""
    monkeypatch.setattr(thread_registry, "resolve", fake_resolve)

    node_cfg = WorkflowNode(
        name="qa_hitl",
        node_type="hitl_v2",
        inputs=[],
        outputs=["user_decision", "refinement_notes", "iteration_count"],
        config={
            "prompt": "Review QA",
            "menu_config": {"options": ["APPROVE", "REFINE", "EXIT"]},
            "context_map": {"goal": "goal"}
        }
    )

    plugin = HITLNodePluginV2()
    fn = plugin.create_node_function(node_cfg)      # <— plugin-built node function

    # Create a tiny graph so the node executes within a runnable context
    g = StateGraph(S)
    g.add_node("qa_hitl", fn)      # <— plugin-built node function
    g.set_entry_point("qa_hitl")
    g.add_edge("qa_hitl", END)

    async with AsyncSqliteSaver.from_conn_string(":memory:") as ckpt:
        app = g.compile(checkpointer=ckpt)
        # In LangGraph 0.6.2, interrupt() returns __interrupt__ result, doesn't raise exception
        result = await app.ainvoke(
            {"goal": "probe", "thread_id": "tid-123"},
            config={"configurable": {"thread_id": "tid-123"}}
        )
        
        # Check that we got an interrupt result
        assert "__interrupt__" in result, f"Expected __interrupt__ key, got: {result}"
        print(f"✅ Got expected __interrupt__ result: {result['__interrupt__']}")
        
        # Verify the interrupt contains our HITL payload
        interrupt_data = result["__interrupt__"][0]
        assert hasattr(interrupt_data, "value"), f"Expected interrupt to have value attribute"
        assert interrupt_data.value["type"] == "hitl_review", f"Expected hitl_review type, got: {interrupt_data.value}"
        print(f"✅ HITL interrupt payload verified: {interrupt_data.value}")

@pytest.mark.asyncio
async def test_langgraph_interrupt_directly():
    """Test that LangGraph interrupt() works correctly in a simple context."""
    
    def simple_interrupt_node(state):
        from langgraph.types import interrupt
        print("🔍 About to call interrupt directly...")
        result = interrupt({"test": "data"})
        print(f"🔍 Direct interrupt returned: {result}")
        return {"result": result}
    
    g = StateGraph(S)
    g.add_node("interrupt", simple_interrupt_node)
    g.set_entry_point("interrupt")
    g.add_edge("interrupt", END)
    
    async with AsyncSqliteSaver.from_conn_string(":memory:") as ckpt:
        app = g.compile(checkpointer=ckpt)
        # In LangGraph 0.6.2, interrupt() returns __interrupt__ result, doesn't raise exception
        result = await app.ainvoke(
            {"goal": "test", "thread_id": "test-123"},
            config={"configurable": {"thread_id": "test-123"}}
        )
        
        # Check that we got an interrupt result
        assert "__interrupt__" in result, f"Expected __interrupt__ key, got: {result}"
        print(f"✅ Got expected __interrupt__ result: {result['__interrupt__']}")
