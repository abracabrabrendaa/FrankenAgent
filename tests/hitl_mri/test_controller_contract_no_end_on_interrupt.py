# tests/hitl_mri/test_controller_contract_no_end_on_interrupt.py
import pytest
from typing import TypedDict, NotRequired, Any, Dict
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command

from core.tools.logging.core.manager import get_logger
from core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2 import HITLNodePluginV2
from core.workflows.default.workflow_config import WorkflowNode, WorkflowConfigLoader
from core.tools.runtime.resource_manager import ResourceManager
from core.tools.runtime import thread_registry

# Simple state schema
class S(TypedDict, total=False):
    goal: str
    thread_id: str
    workflow_context: str
    user_request: str
    user_decision: NotRequired[Dict[str, Any]]

# Force HITL on through your lazy resolver
class WF:
    def get_hitl_config(self, node_name: str):
        if node_name == "qa_hitl":
            return {"enabled": True, "blocking": True}
        return {}

def _fake_resolve(thread_id, key):
    if key == "workflow_config":
        return WF()
    raise KeyError(key)

@pytest.mark.asyncio
async def test_no_workflow_end_on_interrupt(monkeypatch, tmp_path):
    # Hook logger to capture emitted events
    events = []
    logger = get_logger()
    orig_emit = logger.emit
    def spy_emit(event_type, **payload):
        events.append((event_type, payload))
        return orig_emit(event_type, **payload)
    monkeypatch.setattr(logger, "emit", spy_emit, raising=True)

    # Ensure resolver provides HITL enabled
    original_resolve = getattr(thread_registry, "resolve", None)
    monkeypatch.setattr(thread_registry, "resolve", _fake_resolve, raising=True)

    # Build minimal graph with the HITL plugin node
    node_cfg = WorkflowNode(
        name="qa_hitl",
        node_type="hitl_v2",
        inputs=[],
        outputs=["user_decision","refinement_notes","iteration_count"],
        config={
            "prompt":"Review QA results and decide what to do next",
            "menu_config":{"options":["APPROVE","REFINE","EXIT"]}
        }
    )
    plugin = HITLNodePluginV2()
    hitl_fn = plugin.create_node_function(node_cfg)

    g = StateGraph(S)
    g.add_node("qa_hitl", hitl_fn)
    g.set_entry_point("qa_hitl")
    g.add_edge("qa_hitl", END)

    async with AsyncSqliteSaver.from_conn_string(str(tmp_path/"ckpt.sqlite3")) as ckpt:
        app = g.compile(checkpointer=ckpt)
        tid = "controller-contract-1"

        # Attach the real workflow config too (mirrors prod)
        ResourceManager().attach(tid, WorkflowConfigLoader().load_workflow("agent_creation_hitl"))

        # 1) First tick should PAUSE
        result = await app.ainvoke(
            {"goal":"Create a simple agent","workflow_context":"test","user_request":"Create a simple agent","thread_id":tid},
            config={"configurable":{"thread_id":tid}}
        )
        assert "__interrupt__" in result, f"Expected pause, got: {result}"

        # 🔎 ASSERTION: no workflow_end(success) must have been emitted at this point
        offending = [e for e in events if e[0] == "workflow_end" and e[1].get("success") is True]
        assert not offending, f"workflow_end(success) emitted on interrupt: {offending}"
        
        print("✅ Test 1: No workflow_end(success) emitted on interrupt")
        
        # Show what events WERE emitted for debugging
        if events:
            print(f"📊 Events emitted during interrupt: {len(events)}")
            for i, (event_type, payload) in enumerate(events):
                print(f"  {i+1}. {event_type}: {payload}")
        else:
            print("📊 No events emitted during interrupt")
