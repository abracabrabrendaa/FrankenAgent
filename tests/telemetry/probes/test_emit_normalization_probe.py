# tests/test_emit_normalization_probe.py
import logging

def test_emit_normalizes_or_validates(caplog, monkeypatch):
    # Force validation ON via real config
    monkeypatch.setenv("LOG_SCHEMA_VALIDATION", "true")
    # No module reloads here: we care about actual runtime behavior
    caplog.set_level(logging.INFO, logger="app")

    from core.tools.logging.core.manager import emit, get_logger
    from core.tools.logging.sinks.json_file_sink import EnhancedJsonFileSink

    # Attach a temporary JSONL sink to see what actually gets dispatched
    sink = EnhancedJsonFileSink("/tmp/emit_probe.jsonl", buffer_size=1)
    get_logger().register_sink(sink)

    # Intentionally "bad" types
    emit("workflow_start", workflow_name=123)

    # If validation rejected, there should be a validation log and NO record written.
    # If normalization/coercion happened, there will be a dispatch.
    # We don't rely on reading the file; we assert on logs first.
    validation_line = any(
        "Schema validation failed for workflow_start" in (getattr(r, "message", "") or str(r.__dict__))
        for r in caplog.records
    )

    # Now, check whether an actual event log (the DEBUG JSON you saw before) exists.
    event_log_line = any(
        '"event":"workflow_start"' in (getattr(r, "message", "") or str(r.__dict__))
        or '"kind": "workflow_start"' in (getattr(r, "message", "") or str(r.__dict__))
        for r in caplog.records
    )

    # Either we validated-and-blocked, or we normalized-and-dispatched — assert one is true so we learn which.
    assert validation_line ^ event_log_line, (
        "Expected either a validation failure OR a dispatched event, but saw neither or both. "
        "Check manager order: validation must happen before dispatch."
    )
