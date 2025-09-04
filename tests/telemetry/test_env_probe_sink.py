import json
import pytest
from pathlib import Path
from core.tools.logging.bootstrap_utils import reset_bootstrap_state
from core.tools.logging.core.manager import init_logging, get_logger, emit
from core.tools.logging.plugins.sinks.jsonfile import JsonFileSinkPlugin

@pytest.fixture(autouse=True)
def env_and_logger(monkeypatch, tmp_path):
    """Set up isolated environment and logger for each test"""
    # Set test environment FIRST (before any logging initialization)
    monkeypatch.setenv("ENV_PROBE_DEBUG", "true")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("LOG_CONSOLE", "false")
    monkeypatch.setenv("LOG_SCHEMA_VALIDATION", "false")  # Temporarily disable validation
    monkeypatch.setenv("LOG_FILE", "true")
    monkeypatch.setenv("LOG_FILE_PATH", str(tmp_path / "probe.jsonl"))
    
    # Reset bootstrap state to clear any existing logging state
    reset_bootstrap_state()
    
    # Point logs to temporary directory
    log_file = tmp_path / "probe.jsonl"
    
    # Initialize logging system with environment variables (this registers enabled plugins)
    init_logging()
    
    # Get the logger after initialization
    logger = get_logger()
    
    # Manually register JSON sink with test configuration (like test_workflow_logging.py does)
    JsonFileSinkPlugin.register(logger, {
        "path": str(log_file),
        "flush_interval": 0.1,  # Fast flush for testing
        "buffer_size": 100,
        "rotation": {
            "max_bytes": 100_000_000,
            "backup_count": 7
        }
    })
    
    print(f"✅ Logger initialized with env_probe enabled")
    print(f"✅ JSON sink registered at: {log_file}")
    
    yield {"log_file": log_file}
    
    # Flush all sinks to ensure buffered events are written
    if hasattr(logger, "sink_manager") and hasattr(logger.sink_manager, "flush"):
        logger.sink_manager.flush()

def test_env_probe_end_to_end(env_and_logger):
    """Test that env_probe events are properly enriched and written"""
    log_file = env_and_logger["log_file"]
    
    # Debug: Check what sinks are registered
    logger = get_logger()
    print(f"🔍 DEBUG: Logger has {len(logger.sink_manager.sinks)} sinks")
    for i, s in enumerate(logger.sink_manager.sinks):
        print(f"🔍 DEBUG: Sink {i}: {type(s).__name__}")
        wrapped = getattr(s, 'sink', None)
        if wrapped:
            print(f"🔍 DEBUG:   Wrapped: {type(wrapped).__name__}")
    
    # 1) Force the JSON file to be created with a known-good event
    print(f"🔍 DEBUG: Emitting workflow_start event...")
    emit("workflow_start", workflow_name="touch")
    
    print(f"🔍 DEBUG: Flushing sinks...")
    for s in logger.sink_manager.sinks:
        if hasattr(s, "flush"):
            print(f"🔍 DEBUG: Flushing sink {type(s).__name__}")
            s.flush()
        # Also try to flush the underlying sink if it's wrapped
        wrapped = getattr(s, 'sink', None)
        if wrapped and hasattr(wrapped, "flush"):
            print(f"🔍 DEBUG: Flushing wrapped sink {type(wrapped).__name__}")
            wrapped.flush()
    
    print(f"🔍 DEBUG: Checking if file exists at {log_file}")
    print(f"🔍 DEBUG: File exists: {log_file.exists()}")
    if log_file.exists():
        print(f"🔍 DEBUG: File size: {log_file.stat().st_size} bytes")
    
    assert log_file.exists(), f"Log file should exist at {log_file}"
    
    # 2) Now emit the env_probe
    print(f"🔍 DEBUG: Emitting env_probe event...")
    emit("env_probe", probe_point="unit_test")
    for s in logger.sink_manager.sinks:
        if hasattr(s, "flush"):
            s.flush()
        # Also try to flush the underlying sink if it's wrapped
        wrapped = getattr(s, 'sink', None)
        if wrapped and hasattr(wrapped, "flush"):
            wrapped.flush()
    
    # Read and parse the log file
    lines = [json.loads(l) for l in log_file.read_text().splitlines()]
    assert len(lines) > 0, "Log file should contain events"
    
    # Debug: Show what events are actually in the file
    print(f"🔍 DEBUG: Found {len(lines)} events in file:")
    for i, ev in enumerate(lines):
        print(f"🔍 DEBUG: Event {i}: {ev.get('kind', 'unknown')} - {ev.get('workflow_name', ev.get('probe_point', 'no_name'))}")
    
    # Find the env_probe event
    env_probe_events = [e for e in lines if e.get("kind") == "env_probe"]
    
    # If this fails, it means validation dropped env_probe — wire the schema per above.
    assert env_probe_events, "Should have env_probe events (check schema registration / validation)"
    
    # Check the most recent env_probe event
    ev = env_probe_events[-1]
    assert ev["probe_point"] == "unit_test"
    assert ev.get("logger_state") is not None, "Should be enriched with logger state"
    assert "attached" in ev.get("sinks", {}), "Should be enriched with sink status"
