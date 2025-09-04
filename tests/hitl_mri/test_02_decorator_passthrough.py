import pytest

# import your decorator
from core.tools.error.error_wrappers import capture_and_raise
from langgraph.errors import GraphInterrupt


class TestExc(GraphInterrupt):
    """Simulate a GraphInterrupt we expect to pass through unchanged."""
    pass

@capture_and_raise("node")
async def will_interrupt():
    raise TestExc()  # Pass no arguments to use default empty tuple

@pytest.mark.asyncio
async def test_capture_and_raise_passes_interrupt():
    """Test that @capture_and_raise lets GraphInterrupt bubble up unchanged."""
    with pytest.raises(TestExc):
        await will_interrupt()
