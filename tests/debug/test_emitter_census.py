#!/usr/bin/env python3
"""
Emitter Census Test - Identifies exact call sites emitting workflow_start

This test implements the exact "emitter census" described in the user's request
to identify duplicate workflow_start emissions without changing production code.
"""

import traceback
import inspect
from types import SimpleNamespace
from unittest.mock import Mock
from core.tools.logging.base import BaseSink

class TracingSink(BaseSink):
    def __init__(self):
        self.events = []
        self.traces = []  # (event, stack_summary)

    def _capture(self, event: dict):
        # Only capture interesting events to reduce noise
        if event.get("kind") == "workflow_start":
            stack = traceback.extract_stack(limit=30)  # tune if needed
            # Filter out frames from this test file and the sink manager plumbing
            def keep(f):
                fn = (f.filename or "")
                return not any(x in fn for x in [
                    "tests/",                      # your test files
                    "site-packages/logging",       # std logging guts
                    "core/tools/logging/sink",     # your sink plumbing
                ])
            filtered = [f for f in stack if keep(f)]
            self.traces.append((event, filtered))
        self.events.append(event)
    
    def handle(self, event: dict):
        """Handle an event - required by BaseSink interface"""
        self._capture(event)

    # Cover common sink APIs:
    def write(self, e): self._capture(e)
    def emit(self, e): self._capture(e)
    def close(self): pass

def install_tracing_sink():
    # Fresh logger w/ only our tracing sink
    from core.tools.logging.manager import init_logging, get_logger
    import core.tools.logging.manager as mgr
    if hasattr(mgr, "_singleton"):  # brittle but allowed in tests
        mgr._singleton = None
    init_logging()
    logger = get_logger()

    assert hasattr(logger, "sink_manager")
    sm = logger.sink_manager
    if hasattr(sm, "sinks"):
        sm.sinks.clear()

    sink = TracingSink()
    # Prefer public API; fallback to direct append if needed
    if hasattr(sm, "register_sink"):
        sm.register_sink(sink)
    else:
        sm.sinks.append(sink)

    return SimpleNamespace(logger=logger, sink=sink, sink_manager=sm)

def run_workflow_start_and_census():
    env = install_tracing_sink()

    # Build executor & plugins same as production path
    from core.workflows.default.workflow_executor import WorkflowExecutor
    from core.workflows.default.workflow_config import WorkflowConfigLoader

    from core.tools.plugins.base.plugin_factory import PluginFactory

    ex = WorkflowExecutor(WorkflowConfigLoader())
    
    # Create a mock config to trigger plugin setup
    mock_config = Mock()
    mock_config.plugins = None  # This will trigger default plugin loading
    ex._setup_plugins(mock_config)
    
    print(f"Created executor with {len(ex.plugins)} plugins:")
    for i, p in enumerate(ex.plugins):
        print(f"  {i}: {p.__class__.__name__} (enabled: {p.enabled})")

    ctx = {"workflow_name":"test_workflow","config":Mock(),"inputs":{"goal":"x"},"goal":"x"}
    ctx["config"].iter_nodes.return_value = []

    # Trigger lifecycle the way your executor does it in prod.
    # Use PluginFactory.run_lifecycle_event as the executor does
    PluginFactory.run_lifecycle_event(ex.plugins, "workflow_start", ctx)

    # Aggregate unique call sites
    def key_of(trace):
        # choose the last non-test frame as the "emitter"
        frames = trace[1]
        return (frames[-1].filename, frames[-1].lineno, frames[-1].name) if frames else ("<unknown>", 0, "?")

    starts = [t for t in env.sink.traces if t[0].get("workflow_name") == "test_workflow"]
    by_site = {}
    for ev, frames in starts:
        k = key_of((ev, frames))
        by_site.setdefault(k, 0)
        by_site[k] += 1

    print("\n=== WORKFLOW_START EMITTER CENSUS ===")
    print(f"Total workflow_start events captured: {len(starts)}")
    for (file, line, func), count in sorted(by_site.items(), key=lambda x: -x[1]):
        print(f"  {count} ×  {file}:{line}  in {func}")

    # For deeper debugging, dump a sample stack for each site
    print("\n--- Sample stacks per site ---")
    shown = set()
    for ev, frames in starts:
        k = key_of((ev, frames))
        if k in shown: 
            continue
        shown.add(k)
        print(f"\nSite: {k[0]}:{k[1]} in {k[2]}")
        for fr in frames[-10:]:  # last 10 frames for context
            print(f"  {fr.filename}:{fr.lineno} in {fr.name}")

    return starts, by_site

def run_single_plugin_census():
    """Quick binary knife: single-plugin run"""
    print("\n=== SINGLE-PLUGIN CENSUS ===")
    
    env = install_tracing_sink()
    
    from core.workflows.default.workflow_executor import WorkflowExecutor
    from core.workflows.default.workflow_config import WorkflowConfigLoader
    from core.tools.plugins.base.plugin_factory import PluginFactory

    ex = WorkflowExecutor(WorkflowConfigLoader())
    
    # Create a mock config to trigger plugin setup
    mock_config = Mock()
    mock_config.plugins = None  # This will trigger default plugin loading
    ex._setup_plugins(mock_config)
    
    # Filter to only LoggingWorkflowAdapter
    ex.plugins = [p for p in ex.plugins if p.__class__.__name__ == "LoggingWorkflowAdapter"]
    print(f"Filtered to {len(ex.plugins)} LoggingWorkflowAdapter plugins")
    
    ctx = {"workflow_name":"test_workflow","config":Mock(),"inputs":{"goal":"x"},"goal":"x"}
    ctx["config"].iter_nodes.return_value = []

    PluginFactory.run_lifecycle_event(ex.plugins, "workflow_start", ctx)

    starts = [t for t in env.sink.traces if t[0].get("workflow_name") == "test_workflow"]
    print(f"Single plugin run: {len(starts)} workflow_start events")
    
    return starts

def main():
    """Run the complete emitter census"""
    print("🔍 Running Emitter Census for workflow_start events...")
    
    # 1) Full census
    starts, by_site = run_workflow_start_and_census()
    
    # 2) Single plugin test
    single_starts = run_single_plugin_census()
    
    # 3) Analysis
    print(f"\n=== ANALYSIS ===")
    if len(starts) == 1:
        print("✅ Single emission source - no duplicates")
    elif len(starts) == 2:
        print("❌ Duplicate emissions detected")
        if len(single_starts) == 1:
            print("   → Second emitter was another plugin (not LoggingWorkflowAdapter)")
        else:
            print("   → Duplicate within LoggingWorkflowAdapter")
    else:
        print(f"⚠️  Unexpected: {len(starts)} emissions")
    
    return starts, by_site

if __name__ == "__main__":
    main()
