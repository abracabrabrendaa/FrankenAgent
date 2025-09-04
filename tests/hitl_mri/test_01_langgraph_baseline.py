# tests/hitl_mri/test_01_langgraph_baseline.py
from typing import Any, Dict, TypedDict, NotRequired
import pytest

from langgraph.graph import StateGraph, END
from langgraph.errors import GraphInterrupt
from langgraph.types import Command
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver


# Robustly resolve the interrupt FUNCTION across LG versions (never return a module)
def resolve_interrupt():
    # 1) Preferred path (newer LG)
    try:
        from langgraph.types import interrupt as fn
        if callable(fn):
            print(f"🔍 Found interrupt in langgraph.types: {type(fn)}")
            return fn
    except Exception as e:
        print(f"🔍 langgraph.types.interrupt failed: {e}")
        pass
    # 2) Some builds expose a name under prebuilt; it can be a module OR a function
    try:
        from langgraph.prebuilt import interrupt as maybe
        if callable(maybe):                 # function
            print(f"🔍 Found interrupt in langgraph.prebuilt: {type(maybe)}")
            return maybe
        fn = getattr(maybe, "interrupt", None)  # module -> function
        if callable(fn):
            print(f"🔍 Found interrupt in langgraph.prebuilt.interrupt: {type(fn)}")
            return fn
    except Exception as e:
        print(f"🔍 langgraph.prebuilt.interrupt failed: {e}")
        pass
    # 3) Fallback: explicit module import then get function
    try:
        import langgraph.prebuilt.interrupt as mod
        fn = getattr(mod, "interrupt", None)
        if callable(fn):
            print(f"🔍 Found interrupt in langgraph.prebuilt.interrupt module: {type(fn)}")
            return fn
    except Exception as e:
        print(f"🔍 langgraph.prebuilt.interrupt module failed: {e}")
        pass
    raise ImportError("Could not resolve a callable interrupt()")


INTERRUPT = resolve_interrupt()
print(f"🔍 Final INTERRUPT: {type(INTERRUPT)} = {INTERRUPT}")


# Use a TypedDict as the state schema (what StateGraph expects)
class State(TypedDict, total=False):
    decision: NotRequired[Dict[str, Any]]


@pytest.mark.asyncio
async def test_langgraph_interrupt_and_resume_baseline(tmp_path):
    """
    Proves that:
      - interrupt() returns __interrupt__ result on first pass (LangGraph 0.6.2 behavior)
      - resume via Command(resume=...) returns the payload at the same callsite
    """

    def hitl_node(state: State) -> State:
        # First pass: this should return __interrupt__ result, pausing execution
        payload = {"probe": "baseline", "menu": ["APPROVE", "REFINE", "EXIT"]}
        print(f"🔍 About to call INTERRUPT with payload: {payload}")
        print(f"🔍 INTERRUPT type: {type(INTERRUPT)}")
        
        try:
            decision: Any = INTERRUPT(payload)  # returns ONLY after resume
            print(f"🔍 INTERRUPT returned: {decision}")
            # Second pass (after resume): decision is whatever we resumed with
            return {"decision": decision}
        except Exception as e:
            print(f"🔍 INTERRUPT raised exception: {type(e).__name__}: {e}")
            raise

    g = StateGraph(State)
    g.add_node("hitl", hitl_node)
    g.set_entry_point("hitl")
    g.add_edge("hitl", END)

    db = tmp_path / "ckpt.sqlite3"
    async with AsyncSqliteSaver.from_conn_string(str(db)) as ckpt:
        app = g.compile(checkpointer=ckpt)

        tid = "mri-baseline"

        # 1) First invoke should return __interrupt__ result (LangGraph 0.6.2 behavior)
        print(f"🔍 About to invoke graph - expecting __interrupt__ result...")
        result = await app.ainvoke({}, config={"configurable": {"thread_id": tid}})
        print(f"🔍 Graph result: {result}")
        
        # Check that we got an interrupt result
        assert "__interrupt__" in result, f"Expected __interrupt__ key, got: {result}"
        assert isinstance(result["__interrupt__"], list), f"Expected __interrupt__ to be list, got: {type(result['__interrupt__'])}"
        assert len(result["__interrupt__"]) > 0, f"Expected non-empty __interrupt__ list"
        
        interrupt_data = result["__interrupt__"][0]
        print(f"🔍 Interrupt data: {interrupt_data}")
        assert hasattr(interrupt_data, "value"), f"Expected interrupt to have value attribute"
        assert interrupt_data.value == {"probe": "baseline", "menu": ["APPROVE", "REFINE", "EXIT"]}
        
        print(f"✅ Got expected __interrupt__ result - graph paused correctly")

        # 2) Resume and COMPLETE; node receives our payload at the same callsite
        print(f"🔍 About to resume graph...")
        out = await app.ainvoke(
            Command(resume={"action": "APPROVE"}),
            config={"configurable": {"thread_id": tid}},
        )
        print(f"🔍 Resume completed with result: {out}")
        assert "decision" in out, f"Expected decision in result, got: {out}"
        assert out["decision"]["action"] == "APPROVE"
        print(f"✅ Resume completed successfully")
