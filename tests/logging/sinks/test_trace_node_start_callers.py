import inspect, traceback, importlib
import pytest

from core.tools.logging.bootstrap_utils import reset_bootstrap_state
from core.tools.logging.core.manager import init_logging, get_logger

def _install_emit_tracer():
    lg = get_logger()
    calls = []

    orig = lg.emit
    def traced(event_type: str, *args, **kwargs):
        print(f"[TRACER] Intercepted emit: {event_type} with kwargs: {kwargs}")
        if (event_type or kwargs.get("event_type")) == "node_start":
            # capture who called emit
            stack = traceback.extract_stack(limit=12)
            # prune frames inside logging manager
            culprits = [f for f in stack if "core/tools/logging/" not in (f.filename.replace("\\","/"))]
            calls.append({
                "site": f"{culprits[-2].filename}:{culprits[-2].lineno}",
                "func": culprits[-2].name,
                "agent_name": kwargs.get("agent_name"),
                "has_inputs": bool(kwargs.get("inputs")),
            })
        return orig(event_type, *args, **kwargs)
    lg.emit = traced
    return calls, lambda: setattr(lg, "emit", orig)

def _install_display_sink_tracer():
    """Quick runtime test to see if both events hit DisplaySink"""
    from core.display.registry import console_node_start_renderer
    
    calls = []
    orig = console_node_start_renderer
    
    async def traced(payload):
        calls.append({
            "node_name": payload.get("node_name"),
            "agent_name": payload.get("agent_name"),
            "has_inputs": bool(payload.get("inputs")),
            "event_type": payload.get("event_type"),
            "type": payload.get("type")
        })
        print(f"[DISPLAY_TRACER] node_start hit DisplaySink: {payload.get('node_name')} agent={payload.get('agent_name')} inputs={bool(payload.get('inputs'))}")
        return await orig(payload)
    
    # Replace the renderer
    import core.display.registry
    core.display.registry.console_node_start_renderer = traced
    
    return calls, lambda: setattr(core.display.registry, "console_node_start_renderer", orig)

def test_node_start_inputs_are_thin():
    """Sanity assertion: NODE_START must not include config/agents"""
    # Build a mock node_start event with inputs
    ev = {
        "event_type": "node_start",
        "node_name": "test_node",
        "inputs": {
            "iteration_count": 1,
            "user_request": "test",
            "scratch": {"key": "value"},
            # These should NOT be present
            "_workflow_agents": "should_not_be_here",
            "workflow_config": "should_not_be_here"
        }
    }
    
    # Assert that sensitive fields are not included
    assert "_workflow_agents" not in ev.get("inputs", {}), "NODE_START includes _workflow_agents"
    assert "workflow_config" not in ev.get("inputs", {}), "NODE_START includes workflow_config"
    
    # Assert that safe fields are included
    assert "iteration_count" in ev.get("inputs", {}), "NODE_START missing safe field iteration_count"
    assert "user_request" in ev.get("inputs", {}), "NODE_START missing safe field user_request"

def test_serializer_never_auto_expands_unknown_objects():
    """Sanity assertion: Serializer never auto-expands unknown objects"""
    from core.tools.logging.serializers import to_json_safe
    
    class X:
        pass
    
    # Test that unknown objects become compact repr, not expanded
    out = to_json_safe({"x": X()})
    assert isinstance(out["x"], str), f"Expected string repr, got {type(out['x'])}"
    assert out["x"].startswith("<X "), f"Expected <X ...>, got {out['x']}"

def test_trace_two_node_start_callers(monkeypatch):
    reset_bootstrap_state()
    monkeypatch.setenv("LOG_DISPLAY", "false")  # keep quiet
    monkeypatch.setenv("LOG_FILE", "false")     # disable file logging too
    init_logging()

    calls, unpatch = _install_emit_tracer()
    display_calls, display_unpatch = _install_display_sink_tracer()
    try:
        # run the smallest workflow that triggers a single node
        from cli_runner import main  # or import your runner
        # if your runner can be invoked programmatically:
        import subprocess, sys, os
        subprocess.check_call([sys.executable, "cli_runner.py", "agent_creation_with_hitl_mock", "--goal", "probe"])
    finally:
        unpatch()
        display_unpatch()

    # sanity: we should have at least 2 node_start
    assert len(calls) >= 2, f"Expected duplicate node_start, got {calls}"

    # group by call site
    sites = {}
    for c in calls:
        key = (c["site"], c["func"])
        sites.setdefault(key, []).append(c)

    print("[TRACE] node_start sites:")
    for (site, func), group in sites.items():
        print(f"  - {site} :: {func}  count={len(group)}  sample={group[0]}")

    # Expect at least two distinct call sites, one with inputs, one without
    assert any(c["has_inputs"] for c in calls), "Never saw rich node_start with inputs"
    assert any(not c["has_inputs"] for c in calls), "Never saw empty node_start"
    assert len(sites.keys()) >= 2, "node_start emitted from only one place; adjust test runner"
    
    # Check if both events hit DisplaySink
    print(f"[DISPLAY_CHECK] DisplaySink received {len(display_calls)} node_start events")
    for i, call in enumerate(display_calls):
        print(f"  {i+1}. {call}")
    
    # Both events should hit DisplaySink if it's a filter change, not logger instance split
    assert len(display_calls) >= 2, "Expected both events to hit DisplaySink"
