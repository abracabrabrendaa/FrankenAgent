# tests/debug/test_loader_called_once.py
import asyncio
import json
import pytest
import sys
import os
from unittest.mock import patch

# Add current directory to Python path so absolute imports work
sys.path.insert(0, os.getcwd())

# Helper: find the probable origin frame (skip logging/test plumbing; prefer app frames)
def _origin_frame_from_stack(stack):
    EXCLUDE = (
        os.path.join("core", "tools", "logging", "sink_manager.py"),
        os.path.join("core", "tools", "logging", "sinks"),
        os.path.join("core", "tools", "logging", "manager.py"),
        os.path.join("core", "tools", "logging", "plugins"),
        os.path.join("tests", ""),
        os.path.join("venv", ""),
        "site-packages",
    )
    PREFER_INCLUDE = (
        os.path.join("core", "workflows", "default"),
        os.path.join("core", "display"),
        os.path.join("core", "tools", "plugins"),
    )

    def norm(p):
        return os.path.normcase(p.replace("/", os.sep))

    frames = list(reversed(stack))

    for fr in frames:
        fn = norm(fr.filename)
        if any(pref in fn for pref in map(norm, PREFER_INCLUDE)) and not any(
            exc in fn for exc in map(norm, EXCLUDE)
        ):
            return fr

    for fr in frames:
        fn = norm(fr.filename)
        if not any(exc in fn for exc in map(norm, EXCLUDE)):
            return fr

    return stack[-1] if stack else None

@pytest.mark.asyncio
async def test_loader_and_build_called_once():
    from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
    runner = SimpleWorkflowRunner(display_mode="silent")

    load_calls = 0
    build_calls = 0

    def spy_load(self, name):
        nonlocal load_calls
        load_calls += 1
        return orig_load(self, name)

    def spy_build_graph(*args, **kwargs):
        nonlocal build_calls
        build_calls += 1
        return orig_build(*args, **kwargs)

    from core.workflows.default.workflow_config import WorkflowConfigLoader
    from core.workflows.default.workflow_executor import WorkflowExecutor

    orig_load = WorkflowConfigLoader.load_workflow
    
    # The graph building is done by build_simple_graph function, not a method on executor
    from core.workflows.default.simple_graph_builder_new import build_simple_graph
    orig_build = build_simple_graph

    with patch.object(WorkflowConfigLoader, "load_workflow", new=spy_load):
        with patch('core.workflows.default.workflow_executor.build_simple_graph', new=spy_build_graph):
            await asyncio.wait_for(
                runner.run_workflow("agent_creation_with_hitl_mock", {"goal":"x"}),
                timeout=20,
            )

    assert load_calls == 1, f"Config loader invoked {load_calls} times"
    assert build_calls == 1, f"Graph built {build_calls} times"

# Test 1: A/B the display path to isolate display bootstrap as culprit
@pytest.mark.parametrize("mode", ["detailed", "silent"])
@pytest.mark.asyncio
async def test_display_mode_affects_summary_dup(mode, tmp_path, monkeypatch):
    # Arrange
    from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
    from core.tools.logging.core.manager import init_logging, get_logger
    
    init_logging()

    # In-memory tracer sink implementing handle
    class TestSink:
        def __init__(self):
            self.events = []
        def handle(self, event):
            self.events.append(event)
        def emit(self, event):
            self.handle(event)
        def write(self, event):
            self.handle(event)

    tracer = TestSink()
    logger = get_logger()
    sink_manager = getattr(logger, "sink_manager", None)
    if sink_manager and hasattr(sink_manager, "sinks"):
        sink_manager.sinks.clear()
    if sink_manager and hasattr(sink_manager, "register_sink"):
        sink_manager.register_sink(tracer)
    elif sink_manager and hasattr(sink_manager, "sinks"):
        sink_manager.sinks.append(tracer)

    runner = SimpleWorkflowRunner(display_mode=mode)

    # Act
    await asyncio.wait_for(
        runner.run_workflow("agent_creation_with_hitl_mock", {"goal": "x"}),
        timeout=20,
    )

    # Assert
    kinds = [e.get("kind") for e in tracer.events]
    starts = [e for e in tracer.events if e.get("kind") == "workflow_start"]
    summaries = [e for e in tracer.events if e.get("kind") == "workflow_summary"]
    # start should be emitted once (the real run), regardless of mode
    assert len(starts) == 1, f"{mode}: expected 1 workflow_start, got {len(starts)}"
    # duplication shows up at terminal level: two summaries (unknown + named) or summary+end
    if len(summaries) >= 2:
        names = [(s.get("workflow_name") or s.get("name")) for s in summaries]
        assert "unknown" in names and "agent_creation_with_hitl_mock" in names, f"{mode}: summaries per names={names}"
    else:
        ends = [e for e in tracer.events if e.get("kind") == "workflow_end"]
        assert (len(ends) + len(summaries)) >= 2, f"{mode}: expected >=2 terminal signals, got {len(ends) + len(summaries)}"

# Test 2: Stack-trace the emission sites for workflow_start
@pytest.mark.asyncio
async def test_workflow_summary_emission_sites(tmp_path, monkeypatch):
    # Arrange
    from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
    from core.tools.logging.core.manager import init_logging, get_logger
    import traceback
    
    init_logging()
    
    # Custom sink that captures stack traces and computes origin frame
    class StackTraceSink:
        def __init__(self, log_path):
            self.log_path = log_path
            self.events = []
        
        def handle(self, event):
            stack = traceback.extract_stack(limit=200)
            origin = _origin_frame_from_stack(stack)
            event_with_stack = {
                **event,
                "_origin": {
                    "filename": origin.filename if origin else None,
                    "lineno": origin.lineno if origin else None,
                    "name": origin.name if origin else None,
                },
                "stack_tail": [
                    {
                        "filename": frame.filename,
                        "lineno": frame.lineno,
                        "name": frame.name,
                        "line": frame.line
                    }
                    for frame in stack[-8:]
                ],
            }
            self.events.append(event_with_stack)
        def emit(self, event):
            self.handle(event)
        def write(self, event):
            self.handle(event)
    
    sink = StackTraceSink(tmp_path / "events.jsonl")
    # Register custom sink via sink_manager
    logger = get_logger()
    sink_manager = getattr(logger, "sink_manager", None)
    if sink_manager and hasattr(sink_manager, "sinks"):
        sink_manager.sinks.clear()
    if sink_manager and hasattr(sink_manager, "register_sink"):
        sink_manager.register_sink(sink)
    elif sink_manager and hasattr(sink_manager, "sinks"):
        sink_manager.sinks.append(sink)
    
    runner = SimpleWorkflowRunner(display_mode="detailed")

    # Act
    await asyncio.wait_for(
        runner.run_workflow("agent_creation_with_hitl_mock", {"goal": "x"}),
        timeout=20,
    )

    # Assert - explicitly compare unknown vs named terminal origins
    terms = [e for e in sink.events if e.get("kind") in ("workflow_summary", "workflow_end")]
    assert len(terms) >= 2, f"Expected at least 2 terminal events, got {len(terms)}"
    unknown_terms = [t for t in terms if t.get("workflow_name") == "unknown"]
    named_terms = [t for t in terms if t.get("workflow_name") == "agent_creation_with_hitl_mock"]
    assert unknown_terms, "No 'unknown' terminal event captured"
    assert named_terms, "No named terminal event captured"
    a = unknown_terms[0].get("_origin")
    b = named_terms[0].get("_origin")
    print("\nTerminal origins:")
    print("  unknown:", a)
    print("  named  :", b)
    assert a and b and a.get("filename") and b.get("filename"), "No origin frames captured"
    same_file = a["filename"] == b["filename"]
    line_gap = abs((a.get("lineno") or 0) - (b.get("lineno") or 0))
    assert (not same_file) or (line_gap > 5), (
        f"Terminal events share same call site: {a['filename']}:{a.get('lineno')} vs {b['filename']}:{b.get('lineno')}"
    )

# Test 3: Count node executions to prove double run (not double write)
@pytest.mark.asyncio
async def test_node_execution_count(tmp_path, monkeypatch):
    # Arrange
    from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
    from core.tools.logging.core.manager import init_logging, get_logger
    
    init_logging()
    # In-memory tracer sink implementing handle
    class TestSink:
        def __init__(self):
            self.events = []
        def handle(self, event):
            self.events.append(event)
        def emit(self, event):
            self.handle(event)
        def write(self, event):
            self.handle(event)

    tracer = TestSink()
    logger = get_logger()
    sink_manager = getattr(logger, "sink_manager", None)
    if sink_manager and hasattr(sink_manager, "sinks"):
        sink_manager.sinks.clear()
    if sink_manager and hasattr(sink_manager, "register_sink"):
        sink_manager.register_sink(tracer)
    elif sink_manager and hasattr(sink_manager, "sinks"):
        sink_manager.sinks.append(tracer)
    runner = SimpleWorkflowRunner(display_mode="detailed")

    # Act
    await asyncio.wait_for(
        runner.run_workflow("agent_creation_with_hitl_mock", {"goal": "x"}),
        timeout=20,
    )

    # Assert
    node_starts = [e for e in tracer.events if e.get("kind") == "node_start"]
    assert node_starts, "No node_start captured—check sink registration"
    def node_key(e):
        return e.get("node") or e.get("node_name") or e.get("name") or e.get("id")
    first_node = next((node_key(e) for e in node_starts if node_key(e) is not None), None)
    assert first_node, f"node_start events missing recognizable node key; sample keys: {list(node_starts[0].keys())}"
    first_node_executions = sum(1 for e in node_starts if node_key(e) == first_node)
    assert first_node_executions >= 2, \
        f"Expected duplicate execution for '{first_node}', got {first_node_executions}"
    
    print(f"\nFirst node '{first_node}' executed {first_node_executions} times")
    print(f"Total node_start events: {len(node_starts)}")

# Test 4: Disable suspected plugins without touching prod code
@pytest.mark.asyncio
async def test_plugin_disabling_affects_start_count(tmp_path, monkeypatch):
    # Arrange
    from core.workflows.default.workflow_executor import WorkflowExecutor
    from core.workflows.default.workflow_config import WorkflowConfigLoader
    from core.tools.logging.core.manager import init_logging, get_logger
    
    init_logging()
    # In-memory tracer sink
    class TestSink:
        def __init__(self):
            self.events = []
        def handle(self, event):
            self.events.append(event)
        def emit(self, event):
            self.handle(event)
        def write(self, event):
            self.handle(event)

    tracer = TestSink()
    logger = get_logger()
    sink_manager = getattr(logger, "sink_manager", None)
    if sink_manager and hasattr(sink_manager, "sinks"):
        sink_manager.sinks.clear()
    if sink_manager and hasattr(sink_manager, "register_sink"):
        sink_manager.register_sink(tracer)
    elif sink_manager and hasattr(sink_manager, "sinks"):
        sink_manager.sinks.append(tracer)
    
    # Create executor with only LoggingWorkflowAdapter
    ex = WorkflowExecutor(WorkflowConfigLoader())
    ex.plugins = [p for p in ex.plugins if p.__class__.__name__ == "LoggingWorkflowAdapter"]
    
    # Act - run via executor directly
    async def _drain():
        async for _ in ex.execute_workflow("agent_creation_with_hitl_mock", {"goal": "x"}):
            pass
    await asyncio.wait_for(_drain(), timeout=20)

    # Assert - should have only one workflow_start
    starts = [e for e in tracer.events if e.get("kind") == "workflow_start"]
    
    print(f"\nWith only LoggingWorkflowAdapter: {len(starts)} workflow_start events")
    print(f"Plugin count: {len(ex.plugins)}")
    
    # If this drops from 2 to 1, the removed plugins were triggering the bootstrap run
    assert len(starts) == 1, f"Expected 1 workflow_start with minimal plugins, got {len(starts)}"

# Test 5: One smoking gun test - tracing sink with stack frames
@pytest.mark.asyncio
async def test_smoking_gun_stack_trace(tmp_path, monkeypatch):
    # Arrange
    from core.workflows.default.simple_workflow_runner import SimpleWorkflowRunner
    from core.tools.logging.core.manager import init_logging, get_logger
    import traceback
    
    init_logging()
    
    # Custom sink that captures and prints stack traces
    class SmokingGunSink:
        def __init__(self):
            self.terminal = []
        
        def handle(self, event):
            if event.get("kind") in ("workflow_summary", "workflow_end"):
                stack = traceback.extract_stack(limit=200)
                origin = _origin_frame_from_stack(stack)
                self.terminal.append({
                    "event": event,
                    "_origin": {
                        "filename": origin.filename if origin else None,
                        "lineno": origin.lineno if origin else None,
                        "name": origin.name if origin else None,
                    },
                    "stack_tail": [
                        {
                            "filename": f.filename,
                            "lineno": f.lineno,
                            "name": f.name,
                            "line": f.line,
                        }
                        for f in stack[-8:]
                    ],
                })
                
                print(f"\n=== terminal #{len(self.terminal)} ===")
                print(f"Event: {event}")
                print("Origin:", self.terminal[-1]["_origin"]) 
        def emit(self, event):
            self.handle(event)
        def write(self, event):
            self.handle(event)
    
    sink = SmokingGunSink()
    logger = get_logger()
    sink_manager = getattr(logger, "sink_manager", None)
    if sink_manager and hasattr(sink_manager, "sinks"):
        sink_manager.sinks.clear()
    if sink_manager and hasattr(sink_manager, "register_sink"):
        sink_manager.register_sink(sink)
    elif sink_manager and hasattr(sink_manager, "sinks"):
        sink_manager.sinks.append(sink)
    
    runner = SimpleWorkflowRunner(display_mode="detailed")

    # Act
    await asyncio.wait_for(
        runner.run_workflow("agent_creation_with_hitl_mock", {"goal": "x"}),
        timeout=20,
    )
    
    # Assert - compare unknown vs named terminal origins
    assert len(sink.terminal) >= 2, f"Expected at least 2 terminal events, got {len(sink.terminal)}"
    unknown_terms = [t for t in sink.terminal if t["event"].get("workflow_name") == "unknown"]
    named_terms = [t for t in sink.terminal if t["event"].get("workflow_name") == "agent_creation_with_hitl_mock"]
    assert unknown_terms, "No 'unknown' terminal event captured"
    assert named_terms, "No named terminal event captured"
    a = unknown_terms[0]["_origin"]
    b = named_terms[0]["_origin"]
    print(f"\n=== ANALYSIS ===")
    print(f"Terminal (unknown): {a}")
    print(f"Terminal (named):   {b}")
    assert a and b and a.get("filename") and b.get("filename"), "No origin frames captured"
    same_file = a["filename"] == b["filename"]
    line_gap = abs((a.get("lineno") or 0) - (b.get("lineno") or 0))
    assert (not same_file) or (line_gap > 5), (
        f"Terminal events from same call site: {a['filename']}:{a.get('lineno')} vs {b['filename']}:{b.get('lineno')}"
    )
    print(f"✓ Confirmed: Two different call sites for terminal events")
