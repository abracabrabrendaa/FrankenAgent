import os
import types
import pytest

from core.tools.utilities.simple_wrapper import wrap_node_simple


class _FakeSpan:
    def __init__(self):
        self.events = []
        self.attrs = {}

    def add_event(self, name, attributes=None):
        self.events.append((name, dict(attributes or {})))

    def set_attribute(self, key, value):
        self.attrs[key] = value


class _SpanCM:
    def __init__(self, span):
        self._span = span

    def __enter__(self):
        return self._span

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeTracer:
    def __init__(self, span):
        self._span = span

    def start_as_current_span(self, name):
        return _SpanCM(self._span)


class _DummyNodeConfig:
    def __init__(self):
        self.name = "dummy"
        self.node_type = "agent"
        self.outputs = ["foo"]
        self.config = {"state_validation": {"required_keys": ["foo"], "types": {"foo": "int"}}}


@pytest.mark.asyncio
async def test_wrap_node_simple_emits_state_events(monkeypatch):
    os.environ["ENABLE_STATE_TRACE"] = "true"

    fake_span = _FakeSpan()
    tracer = _FakeTracer(fake_span)

    # Patch OpenTelemetry trace module used by wrapper
    import opentelemetry.trace as _trace

    monkeypatch.setattr(_trace, "get_tracer", lambda *a, **k: tracer)
    monkeypatch.setattr(_trace, "get_current_span", lambda: fake_span)

    # Build wrapped node
    cfg = _DummyNodeConfig()

    async def node_fn(state, config=None, runtime=None):
        # Simulate producing an output key
        return {"foo": 123}

    wrapped = wrap_node_simple(cfg, node_fn)

    # Execute with minimal state
    state = {"thread_id": "t1", "execution_id": "e1"}
    updates = await wrapped(state)

    # Assertions: updates and emitted events
    assert updates.get("foo") == 123

    event_names = [e[0] for e in fake_span.events]
    assert "state.mutation" in event_names
    assert "state.diff" in event_names


