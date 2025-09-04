# tests/hitl_mri/test_controller_contract_threadid_consistency.py
import pytest
from typing import TypedDict, Any, Dict
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from core.tools.logging.core.manager import get_logger
from core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2 import HITLNodePluginV2
from core.workflows.default.workflow_config import WorkflowNode, WorkflowConfigLoader
from core.tools.runtime.resource_manager import ResourceManager
from core.tools.runtime import thread_registry

class S(TypedDict, total=False):
    goal: str
    thread_id: str
    workflow_context: str
    user_request: str

class WF:
    def get_hitl_config(self, node_name: str):
        return {"enabled": True, "blocking": True} if node_name == "qa_hitl" else {}

def _fake_resolve(thread_id, key):
    if key == "workflow_config":
        return WF()
    raise KeyError(key)

@pytest.mark.asyncio
async def test_thread_id_consistency(monkeypatch, tmp_path):
    # Capture all emissions
    events = []
    logger = get_logger()
    orig_emit = logger.emit
    def spy_emit(et, **payload):
        events.append((et, payload))
        return orig_emit(et, **payload)
    monkeypatch.setattr(logger, "emit", spy_emit, raising=True)

    monkeypatch.setattr(thread_registry, "resolve", _fake_resolve, raising=True)

    node_cfg = WorkflowNode(
        name="qa_hitl",
        node_type="hitl_v2",
        inputs=[], outputs=[],
        config={"prompt":"Review","menu_config":{"options":["APPROVE","REFINE","EXIT"]}}
    )
    app_node = HITLNodePluginV2().create_node_function(node_cfg)

    g = StateGraph(S)
    g.add_node("qa_hitl", app_node)
    g.set_entry_point("qa_hitl")
    g.add_edge("qa_hitl", END)

    async with AsyncSqliteSaver.from_conn_string(str(tmp_path/"ckpt.sqlite3")) as ckpt:
        app = g.compile(checkpointer=ckpt)
        tid = "controller-contract-2"
        ResourceManager().attach(tid, WorkflowConfigLoader().load_workflow("agent_creation_hitl"))

        # invoke to pause
        await app.ainvoke(
            {"goal":"X","workflow_context":"Y","user_request":"Z","thread_id":tid},
            config={"configurable":{"thread_id":tid}}
        )

        # Extract thread ids seen in emissions
        lg_tid_seen = tid
        emitted_tids = [p.get("thread_id") for (et,p) in events if "thread_id" in p]

        # There should NOT be any different thread_id on any emission related to this run
        bad = [x for x in emitted_tids if x and x != lg_tid_seen]
        assert not bad, f"Mismatched thread_id in emissions. LangGraph:{lg_tid_seen}, Emitted:{set(emitted_tids)}"
        
        print("✅ Test 2: Thread ID consistency maintained across all emissions")
        
        # Show what thread IDs were seen for debugging
        if emitted_tids:
            print(f"📊 Thread IDs in emissions: {set(emitted_tids)}")
            print(f"📊 LangGraph thread ID: {lg_tid_seen}")
        else:
            print("📊 No thread_id fields found in emissions")
            
        # Show all events for debugging
        if events:
            print(f"📊 Total events captured: {len(events)}")
            for i, (event_type, payload) in enumerate(events):
                print(f"  {i+1}. {event_type}: {payload}")
