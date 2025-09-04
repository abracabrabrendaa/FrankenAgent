import pytest
from core.tools.runtime.thread_registry import resolve, register_factories
from core.workflows.default.workflow_config import WorkflowConfigLoader


def test_workflow_config_seeding():
    """Test that workflow configuration is properly seeded in thread registry."""
    
    # Load a real workflow configuration
    loader = WorkflowConfigLoader()
    cfg = loader.load_workflow("agent_creation_hitl")
    
    # Create a test thread ID
    thread_id = "test-thread-config-seeding"
    
    # Register the workflow_config factory
    factories = {
        "workflow_config": lambda: cfg
    }
    register_factories(thread_id, factories)
    
    # Verify the workflow config can be resolved
    workflow_config = resolve(thread_id, "workflow_config")
    assert workflow_config is not None
    assert hasattr(workflow_config, "get_hitl_config")
    
    # Verify HITL configuration for specific nodes
    qa_hitl_config = workflow_config.get_hitl_config("qa_hitl")
    assert qa_hitl_config is not None
    assert "enabled" in qa_hitl_config
    assert "blocking" in qa_hitl_config
    
    # Verify the configuration has the expected structure
    print(f"qa_hitl HITL config: {qa_hitl_config}")
    print(f"workflow_config type: {type(workflow_config)}")
    print(f"workflow_config methods: {[m for m in dir(workflow_config) if not m.startswith('_')]}")


def test_hitl_config_inheritance():
    """Test that HITL configuration inheritance works correctly."""
    
    # Load a real workflow configuration
    loader = WorkflowConfigLoader()
    cfg = loader.load_workflow("agent_creation_hitl")
    
    # Test inheritance: global defaults → workflow-level → node-level → hard defaults
    qa_hitl_config = cfg.get_hitl_config("qa_hitl")
    
    # Should have all required fields with sensible defaults
    assert "enabled" in qa_hitl_config
    assert "blocking" in qa_hitl_config
    assert "enable_rewrite" in qa_hitl_config
    assert "enable_comment" in qa_hitl_config
    assert "rewrite_threshold" in qa_hitl_config
    
    print(f"qa_hitl inherited config: {qa_hitl_config}")


if __name__ == "__main__":
    # Run the tests
    test_workflow_config_seeding()
    test_hitl_config_inheritance()
    print("✅ All configuration seeding tests passed!")
