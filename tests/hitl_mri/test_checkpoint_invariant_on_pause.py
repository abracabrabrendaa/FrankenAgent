import pytest
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import StateGraph, END
from langgraph.types import Command

@pytest.mark.asyncio
async def test_only_interrupt_written_before_resume(tmp_path):
    """
    Compile a minimal graph with your production wrappers ON, pause once,
    then inspect the checkpoint. There must be no hitl_* or user_decision writes
    at the same checkpoint as the __interrupt__ key.
    """
    # Build a tiny graph that routes to qa_hitl as in production
    from core.workflows.default.workflow_config import WorkflowNode
    from core.tools.node_types.hitl_nodes.hitl_node_type_plugin_v2 import HITLNodePluginV2
    from core.tools.utilities.simple_wrapper import wrap_node_simple

    node_cfg = WorkflowNode(
        name="qa_hitl",
        node_type="hitl_v2",
        inputs=[], outputs=["user_decision"],
        config={"prompt": "Review QA", "menu_config": {"options": ["APPROVE","REFINE","EXIT"]}}
    )
    hitl_fn = HITLNodePluginV2().create_node_function(node_cfg)
    wrapped = wrap_node_simple(node_cfg, hitl_fn)

    class S(dict): pass  # loose state

    g = StateGraph(S)
    g.add_node("qa_hitl", wrapped)
    g.set_entry_point("qa_hitl")
    g.add_edge("qa_hitl", END)

    db = tmp_path / "ckpt.sqlite3"
    async with AsyncSqliteSaver.from_conn_string(str(db)) as ckpt:
        app = g.compile(checkpointer=ckpt)

        tid = "ckpt-invariant"
        first = await app.ainvoke({"goal":"x","thread_id":tid}, config={"configurable":{"thread_id":tid}})

        # Must have paused
        assert "__interrupt__" in first, first

        # Now inspect the raw checkpoint rows - use correct schema
        import sqlite3, msgpack
        con = sqlite3.connect(str(db))
        try:
            # First, let's see what tables and schema we actually have
            tables = con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            print(f"🔍 Available tables: {[t[0] for t in tables]}")
            
            # Check the checkpoints table schema
            ckpt_schema = con.execute("PRAGMA table_info(checkpoints)").fetchall()
            print(f"🔍 Checkpoints table schema: {ckpt_schema}")
            
            # Check the writes table schema
            writes_schema = con.execute("PRAGMA table_info(writes)").fetchall()
            print(f"🔍 Writes table schema: {writes_schema}")
            
            # Get all checkpoints
            rows = con.execute("SELECT * FROM checkpoints").fetchall()
            print(f"🔍 All checkpoints: {rows}")
            assert rows, "no checkpoints found"

            # Find the last checkpoint - use the correct column name
            # Based on the schema output, find the right column
            ckpt_columns = [col[1] for col in ckpt_schema]
            print(f"🔍 Checkpoint columns: {ckpt_columns}")
            
            # Try to find the checkpoint ID column
            id_column = None
            for col in ckpt_columns:
                if 'id' in col.lower() or 'key' in col.lower():
                    id_column = col
                    break
            
            if not id_column:
                # Fallback: just use the first row
                last_checkpoint = rows[-1]
                print(f"🔍 Using last checkpoint row: {last_checkpoint}")
            else:
                # Use the identified ID column
                last = con.execute(f"SELECT {id_column} FROM checkpoints ORDER BY rowid DESC LIMIT 1").fetchone()[0]
                print(f"🔍 Last checkpoint ID: {last}")
                
                # Read writes mapped to that checkpoint
                # First, let's see what's in the writes table
                all_writes = con.execute("SELECT * FROM writes").fetchall()
                print(f"🔍 All writes: {all_writes}")
                
                # Try to find the checkpoint_id column in writes
                writes_columns = [col[1] for col in writes_schema]
                print(f"🔍 Writes columns: {writes_columns}")
                
                ckpt_id_col = None
                for col in writes_columns:
                    if 'checkpoint' in col.lower() or 'id' in col.lower():
                        ckpt_id_col = col
                        break
                
                if ckpt_id_col:
                    kv = con.execute(
                        f"SELECT channel, value FROM writes WHERE {ckpt_id_col} = ?",
                        (last,)
                    ).fetchall()
                    keys = [k for k, _ in kv]
                    print(f"🔍 Keys at checkpoint {last}: {keys}")

                    # The invariant: only __interrupt__ (and possibly branch:to:qa_hitl) exist pre-resume
                    forbidden = [k for k in keys if k.startswith("hitl_") or k in ("user_decision","refinement_notes")]
                    assert not forbidden, f"Unexpected pre-resume writes at checkpoint {last}: {forbidden}"

                    # Extra: __interrupt__'s payload must be msgpack of an Interrupt
                    intr = [v for k, v in kv if k == "__interrupt__"]
                    assert intr, f"no __interrupt__ row at checkpoint {last}"
                    # sanity-unpack; do not fail if msgpack ext unknown — just ensure it's not a plain dict
                    try:
                        unpacked = msgpack.unpackb(intr[0], raw=False, strict_map_key=False)
                    except Exception:
                        unpacked = None
                    assert unpacked is not None, "interrupt payload not msgpack-unpackable; provider may be mocked"
                else:
                    print("🔍 Could not find checkpoint_id column in writes table")
                    # Just check if __interrupt__ exists anywhere
                    all_keys = con.execute("SELECT channel FROM writes").fetchall()
                    keys = [k[0] for k in all_keys]
                    print(f"🔍 All keys in writes: {keys}")
                    
                    # Check if __interrupt__ exists
                    assert "__interrupt__" in keys, "No __interrupt__ found in writes table"
                    
                    # Check for forbidden keys
                    forbidden = [k for k in keys if k.startswith("hitl_") or k in ("user_decision","refinement_notes")]
                    assert not forbidden, f"Unexpected pre-resume writes: {forbidden}"
        finally:
            con.close()

        # Resume and ensure completion
        out = await app.ainvoke(Command(resume={"action":"APPROVE"}), config={"configurable":{"thread_id":tid}})
        assert "__interrupt__" not in out
