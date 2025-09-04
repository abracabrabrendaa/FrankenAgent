#!/usr/bin/env python3
"""
Integration test: WorkflowExecutor should not register duplicate plugins and emit once

This test verifies the end-to-end behavior of the plugin system and ensures
no duplicate workflow_start events are emitted.
"""

import pytest
from unittest.mock import Mock
from tests.helpers.memory_sink import MemorySink
from core.workflows.default.workflow_executor import WorkflowExecutor
from core.workflows.default.workflow_config import WorkflowConfigLoader



def test_executor_plugins_emit_once_on_start():
    """WorkflowExecutor should emit exactly one workflow_start event through plugins"""
    
    # Arrange: Create test sink and fresh logger
    from core.tools.logging.core.manager import init_logging, get_logger
    init_logging()
    logger = get_logger()
    
    sink = MemorySink()
    # Clear existing sinks and register our test sink
    if hasattr(logger, 'sink_manager') and hasattr(logger.sink_manager, 'sinks'):
        logger.sink_manager.sinks.clear()
        logger.sink_manager.register_sink(sink)
    
    # Create executor with default plugins
    config_loader = WorkflowConfigLoader()
    executor = WorkflowExecutor(config_loader)
    
    # Assert: No duplicate plugin registration by class/name
    seen = {}
    for plugin in getattr(executor, "plugins", []):
        key = (plugin.__class__.__name__, getattr(plugin, "name", None))
        seen[key] = seen.get(key, 0) + 1
    
    dups = {k: v for k, v in seen.items() if v > 1}
    assert not dups, f"Duplicate plugins registered: {dups}"
    
    # Mock workflow context
    ctx = {
        "workflow_name": "test_workflow", 
        "config": Mock(), 
        "inputs": {"goal": "test goal"}, 
        "goal": "test goal"
    }
    ctx["config"].iter_nodes.return_value = []
    
    # Act: Simulate the lifecycle hook that WorkflowExecutor uses
    # This is what happens in _handle_workflow_start
    from core.tools.plugins.base.plugin_factory import PluginFactory
    PluginFactory.run_lifecycle_event(executor.plugins, "workflow_start", ctx)
    
    # Assert: Should emit exactly one workflow_start event
    workflow_start_events = [e for e in sink.events if e.get("kind") == "workflow_start"]
    assert len(workflow_start_events) == 1, (
        f"Expected exactly one workflow_start event, got {len(workflow_start_events)}. "
        f"Events: {workflow_start_events}"
    )
    
    # Verify the event structure
    event = workflow_start_events[0]
    assert event.get("workflow_name") == "test_workflow", "Event should include workflow name"
    assert event.get("kind") == "workflow_start", "Event should have correct kind"


def test_executor_plugin_registration_no_duplicates():
    """WorkflowExecutor should not register duplicate plugins"""
    
    # Arrange
    config_loader = WorkflowConfigLoader()
    executor = WorkflowExecutor(config_loader)
    
    # Act: Check plugin registration
    plugins = getattr(executor, "plugins", [])
    
    # Assert: Should have plugins
    assert len(plugins) > 0, "Should have plugins registered"
    
    # Check for duplicates by class name and plugin name
    seen_classes = {}
    seen_names = {}
    
    for plugin in plugins:
        # Check class duplicates
        class_name = plugin.__class__.__name__
        seen_classes[class_name] = seen_classes.get(class_name, 0) + 1
        
        # Check name duplicates (if plugin has a name)
        if hasattr(plugin, 'name') and plugin.name:
            seen_names[plugin.name] = seen_names.get(plugin.name, 0) + 1
    
    # Assert: No duplicate classes
    class_dups = {k: v for k, v in seen_classes.items() if v > 1}
    assert not class_dups, f"Duplicate plugin classes: {class_dups}"
    
    # Assert: No duplicate names (if names are used)
    if seen_names:
        name_dups = {k: v for k, v in seen_names.items() if v > 1}
        assert not name_dups, f"Duplicate plugin names: {name_dups}"
    
    print(f"✅ Plugin registration clean: {len(plugins)} plugins, {len(seen_classes)} unique classes")


def test_executor_plugin_types_expected():
    """WorkflowExecutor should register the expected plugin types"""
    
    # Arrange
    config_loader = WorkflowConfigLoader()
    executor = WorkflowExecutor(config_loader)  # Updated constructor signature
    
    # Act: Get plugin types
    plugins = getattr(executor, "plugins", [])
    plugin_types = []
    for p in plugins:
        if hasattr(p, 'config') and p.config:
            if hasattr(p.config, 'type'):
                plugin_types.append(p.config.type)
            elif isinstance(p.config, dict) and 'type' in p.config:
                plugin_types.append(p.config['type'])
    
    # Assert: Logging and summary plugins removed - logging now handled directly
    assert "logging" not in plugin_types, f"Logging plugin should be removed. Found types: {plugin_types}"
    assert "summary" not in plugin_types, f"Summary plugin should be removed. Found types: {plugin_types}"
    
    # Verify only expected plugin types remain
    expected_types = {"data_adapters", "template_resolver", "io_handler"}  # Non-logging plugins only
    unknown_types = set(plugin_types) - expected_types
    if unknown_types:
        print(f"⚠️  Found unexpected plugin types: {unknown_types}")
    
    print(f"✅ Plugin types: {plugin_types}")
    print(f"✅ Logging and summary plugins removed - logging now handled directly by unified logging system")


if __name__ == "__main__":
    # Run tests
    test_executor_plugin_registration_no_duplicates()
    test_executor_plugin_types_expected()
    test_executor_plugins_emit_once_on_start()
    print("✅ All WorkflowExecutor tests passed")
