import inspect
import pytest

def _resolve_expected():
    # The only acceptable provider in production
    from langgraph.types import interrupt as native
    return native

@pytest.mark.asyncio
async def test_interrupt_provider_is_native_in_prod_path(monkeypatch):
    """
    Fails if your with_hitl/get_langgraph_interrupt returns a mock/stand-in
    (anything not from langgraph.types).
    """
    from core.tools.hitl.utils import get_langgraph_interrupt
    fn = get_langgraph_interrupt()
    assert callable(fn), "get_langgraph_interrupt() must return a callable"

    native = _resolve_expected()

    # Same object OR at least same module and qualname
    same_obj = fn is native
    same_origin = (
        inspect.getmodule(fn).__name__ == "langgraph.types"
        and getattr(fn, "__name__", "") == getattr(native, "__name__", "")
    )
    assert same_obj or same_origin, (
        f"Non-native interrupt provider in use: {inspect.getmodule(fn).__name__}.{getattr(fn,'__name__','<?>')} "
        f"(expected langgraph.types.interrupt). This will auto-resume."
    )
