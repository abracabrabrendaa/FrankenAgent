# tests/test_validation_contract.py
import logging
import types
import pytest

def test_emit_calls_validation_and_blocks_dispatch(monkeypatch, caplog):
    """
    Contract check:
      - emit() MUST call schema_utils.validate_event() when validation is enabled
      - On validation failure, emit() MUST NOT dispatch to sinks
      - Optional: it SHOULD surface a failure message (caplog OR stderr)
    """
    # Arrange
    import core.tools.logging.core.manager as mgr
    import core.tools.logging.schema_utils as su

    # Force "validation enabled" without relying on env caching
    mock_config = types.SimpleNamespace(
        enable_schema_validation=True,
        log_level="DEBUG",
        sinks={},
        listeners={},
        should_load_plugin=lambda name: False,
        get_plugin_config=lambda name: {}
    )
    monkeypatch.setattr(
        mgr.UnifiedLoggingConfig, "from_env",
        staticmethod(lambda: mock_config)
    )

    called = {"times": 0, "args": None}
    def fake_validate_event(kind, payload):
        called["times"] += 1
        called["args"] = (kind, dict(payload))
        return False, [{"msg": "forced failure"}]  # force a failure

    monkeypatch.setattr(su, "validate_event", fake_validate_event, raising=True)

    # A tiny sink to detect dispatch
    from core.tools.logging.base import BaseSink
    
    class CountingSink(BaseSink):
        def __init__(self): self.count = 0
        def handle(self, event): self.count += 1
        # provide flush for safety with any test harness
        def flush(self): pass

    sink = CountingSink()
    logger = mgr.get_logger()
    logger.register_sink(sink)

    caplog.set_level(logging.INFO, logger="app")

    # Act
    mgr.emit("workflow_start", workflow_name="anything-invalid-by-contract")

    # Assert
    assert called["times"] >= 1, "validate_event() was never called by emit()"
    assert sink.count == 0, "emit() dispatched to sinks even though validation failed"

    # Prefer a strong assertion on messaging if your code logs it; keep flexible:
    failed_lines = [
        r for r in caplog.records
        if "Schema validation failed" in (getattr(r, "message", "") or str(r.__dict__))
    ]
    # It's OK if messaging is absent; the critical contract is 'no dispatch'.
    # If you require messaging, uncomment the next line:
    # assert failed_lines, "Validation failed but no 'Schema validation failed' log was emitted."


def test_emit_skips_validation_when_disabled_and_dispatches(monkeypatch):
    """
    Contract check:
      - When validation is disabled, emit() MUST NOT call validate_event()
      - It MUST dispatch to sinks normally
    """
    import core.tools.logging.core.manager as mgr
    import core.tools.logging.schema_utils as su
    from core.tools.logging.base import BaseSink

    # Force "validation disabled"
    mock_config = types.SimpleNamespace(
        enable_schema_validation=False,
        log_level="DEBUG",
        sinks={},
        listeners={},
        should_load_plugin=lambda name: False,
        get_plugin_config=lambda name: {}
    )
    monkeypatch.setattr(
        mgr.UnifiedLoggingConfig, "from_env",
        staticmethod(lambda: mock_config)
    )

    # If validate_event gets called, we want to know immediately
    def boom(*a, **k):
        raise AssertionError("validate_event() should not be called when validation is disabled")
    monkeypatch.setattr(su, "validate_event", boom, raising=True)

    class CountingSink(BaseSink):
        def __init__(self): self.count = 0
        def handle(self, event): self.count += 1
        def flush(self): pass

    sink = CountingSink()
    logger = mgr.get_logger()
    logger.register_sink(sink)

    # Act
    mgr.emit("workflow_start", workflow_name="ok")

    # Assert
    assert sink.count >= 1, "emit() did not dispatch when validation is disabled"
