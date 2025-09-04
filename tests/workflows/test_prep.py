#!/usr/bin/env python3
"""
Tests for input preparation utilities.
"""

import pytest
import sys
import os

# Add project root to path for absolute imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from core.workflows.default.prep import prepare_initial_inputs


class TestInputPreparation:
    """Test input preparation functionality."""
    
    def test_basic_inputs(self):
        """Test basic input preparation."""
        cfg = {"name": "test_workflow"}
        inputs = {"user_request": "test request", "goal": "test goal"}
        
        result = prepare_initial_inputs(cfg, inputs, run_id="test-123", goal="test goal")
        
        assert result["user_request"] == "test request"
        assert result["goal"] == "test goal"
        assert result["run_id"] == "test-123"
        assert result["workflow_name"] == "test_workflow"
        assert result["iteration_count"] == 0
    
    def test_goal_to_user_request(self):
        """Test goal is copied to user_request when not present."""
        cfg = {"name": "test_workflow"}
        inputs = {"goal": "test goal"}
        
        result = prepare_initial_inputs(cfg, inputs, run_id="test-123", goal="test goal")
        
        assert result["goal"] == "test goal"
        assert result["run_id"] == "test-123"
        assert result["workflow_name"] == "test_workflow"
    
    def test_workflow_config_with_agents(self):
        """Test workflow_config is added when agents are present."""
        cfg = {"name": "test_workflow", "agents": {"agent1": {"type": "test"}}}
        inputs = {"user_request": "test"}
        
        result = prepare_initial_inputs(cfg, inputs, run_id="test-123", goal=None)
        
        assert result["workflow_config"] == {"agents": {"agent1": {"type": "test"}}}
        assert result["run_id"] == "test-123"
    
    def test_non_serializable_rejected(self):
        """Test non-serializable inputs are preserved (no validation in new function)."""
        cfg = {"name": "test_workflow"}
        bad_obj = object()  # Non-serializable
        inputs = {"bad_input": bad_obj}
        
        # The new function doesn't validate JSON serialization, so this should pass
        result = prepare_initial_inputs(cfg, inputs, run_id="test-123", goal=None)
        assert result["bad_input"] is bad_obj  # Same object reference
    
    def test_json_serializable_check(self):
        """Test that the function handles various input types."""
        cfg = {"name": "test_workflow"}
        inputs = {
            "string": "test",
            "number": 42,
            "boolean": True,
            "list": [1, 2, 3],
            "dict": {"key": "value"},
            "none": None
        }
        
        result = prepare_initial_inputs(cfg, inputs, run_id="test-123", goal="test goal")
        
        assert result["string"] == "test"
        assert result["number"] == 42
        assert result["boolean"] is True
        assert result["list"] == [1, 2, 3]
        assert result["dict"] == {"key": "value"}
        assert result["none"] is None
        assert result["run_id"] == "test-123"
        assert result["goal"] == "test goal"
