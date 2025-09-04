#!/usr/bin/env python3
"""
Quick test to verify iteration counter works after removing the first-write-wins guard
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.tools.node_types.base.universal_utilities_mixin import UniversalUtilitiesMixin
from core.workflows.default.workflow_config import WorkflowNode

def test_iteration_counter():
    """Test that iteration counter can be updated multiple times"""
    
    # Create a mock node config
    node_config = WorkflowNode(
        name="test_node",
        node_type="test",
        outputs=["iteration_count", "agent_spec"],
        inputs=["goal"]
    )
    
    # Create the mixin
    mixin = UniversalUtilitiesMixin()
    
    # Initial state
    state = {
        "iteration_count": 1,
        "agent_spec": "initial_spec",
        "goal": "test goal"
    }
    
    # First iteration - should update both fields
    result1 = {
        "iteration_count": 2,
        "agent_spec": "updated_spec_v1"
    }
    
    updated1 = mixin._apply_io_mapping(node_config, result1, state)
    print(f"✅ First iteration: {updated1}")
    
    # Second iteration - should update both fields again
    result2 = {
        "iteration_count": 3,
        "agent_spec": "updated_spec_v2"
    }
    
    updated2 = mixin._apply_io_mapping(node_config, result2, state)
    print(f"✅ Second iteration: {updated2}")
    
    # Verify both fields were updated
    assert updated1["iteration_count"] == 2, f"Expected 2, got {updated1['iteration_count']}"
    assert updated1["agent_spec"] == "updated_spec_v1", f"Expected updated_spec_v1, got {updated1['agent_spec']}"
    assert updated2["iteration_count"] == 3, f"Expected 3, got {updated2['iteration_count']}"
    assert updated2["agent_spec"] == "updated_spec_v2", f"Expected updated_spec_v2, got {updated2['agent_spec']}"
    
    print("✅ All tests passed! The guard removal is working correctly.")

if __name__ == "__main__":
    test_iteration_counter() 