"""
Test HITL Workflow Configuration Issue

This test verifies the exact problem in the workflow config:
- The qa_hitl node is missing "hitl": {"enabled": true}
- This causes get_hitl_config("qa_hitl") to return {"enabled": false}
- Which makes the plugin skip interrupt() and return immediately
"""

import pytest
from core.workflows.default.workflow_config import WorkflowConfigLoader

def test_qa_hitl_node_missing_hitl_enabled():
    """
    Test that the qa_hitl node is missing the required HITL configuration
    """
    cfg = WorkflowConfigLoader().load_workflow("agent_creation_hitl")
    
    # Find the qa_hitl node
    qa_hitl_node = cfg.get_node("qa_hitl")
    assert qa_hitl_node is not None, "qa_hitl node should exist"
    
    print(f"qa_hitl node config: {qa_hitl_node.config}")
    print(f"qa_hitl node hitl: {qa_hitl_node.hitl}")
    
    # The node should have HITL configuration
    assert qa_hitl_node.hitl is not None, "qa_hitl node should have HITL config"
    assert qa_hitl_node.hitl.get("enabled") == True, "qa_hitl node should have enabled: true"
    assert qa_hitl_node.hitl.get("blocking") == True, "qa_hitl node should have blocking: true"

def test_workflow_hitl_defaults_are_disabled():
    """
    Test that the workflow-level HITL defaults are disabled
    """
    cfg = WorkflowConfigLoader().load_workflow("agent_creation_hitl")
    
    print(f"Workflow HITL defaults: {cfg.hitl_defaults}")
    
    # The workflow has global HITL disabled by default
    assert cfg.hitl_defaults is not None, "Workflow should have HITL defaults"
    assert cfg.hitl_defaults.get("enabled") == False, "Workflow HITL defaults should be disabled"
    
    # This means nodes need to explicitly override with enabled: true

def test_get_hitl_config_returns_disabled_for_qa_hitl():
    """
    Test that get_hitl_config("qa_hitl") returns enabled: false
    """
    cfg = WorkflowConfigLoader().load_workflow("agent_creation_hitl")
    
    hitl_config = cfg.get_hitl_config("qa_hitl")
    print(f"HITL config for qa_hitl: {hitl_config}")
    
    # This should be False because:
    # 1. Global defaults: enabled: false
    # 2. Node-level override: missing (no "hitl": {"enabled": true})
    # 3. So get_hitl_config() returns enabled: false
    assert hitl_config["enabled"] == False, "Expected HITL to be disabled for qa_hitl"
    
    # This explains the plugin behavior:
    # - Plugin calls workflow_config.get_hitl_config("qa_hitl")
    # - Gets {"enabled": false}
    # - Skips interrupt() and returns immediately
    # - Logs: "🔍 HITL v2 disabled for node qa_hitl"

def test_what_needs_to_be_fixed():
    """
    Test shows exactly what needs to be added to the workflow config
    """
    cfg = WorkflowConfigLoader().load_workflow("agent_creation_hitl")
    
    # Current state
    qa_hitl_node = cfg.get_node("qa_hitl")
    current_hitl = qa_hitl_node.hitl or {}
    
    print(f"Current qa_hitl HITL config: {current_hitl}")
    
    # What needs to be added to the JSON:
    required_config = {
        "enabled": True,
        "blocking": True
    }
    
    print(f"Required HITL config: {required_config}")
    print(f"Missing keys: {set(required_config.keys()) - set(current_hitl.keys())}")
    
    # The workflow config JSON needs this addition:
    print("\nTo fix this, add to the qa_hitl node in agent_creation_hitl.json:")
    print('  "hitl": {')
    print('    "enabled": true,')
    print('    "blocking": true')
    print('  }')
    
    # Verify that if we had this config, it would work
    if current_hitl.get("enabled") == True:
        print("✅ HITL is already enabled for qa_hitl")
    else:
        print("❌ HITL is disabled for qa_hitl - this needs to be fixed")
