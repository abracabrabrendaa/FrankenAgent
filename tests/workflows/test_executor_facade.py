#!/usr/bin/env python3
"""
Tests for the new thin executor façade.
"""

import pytest
from unittest.mock import Mock, AsyncMock
from core.workflows.default.workflow_executor import WorkflowExecutor


class TestWorkflowExecutorFacade:
    """Test the thin executor façade functionality."""
    
    def test_executor_creation(self):
        """Test that the executor can be created."""
        config_loader = Mock()
        executor = WorkflowExecutor(config_loader)
        assert executor is not None
        assert hasattr(executor, "start_stream")
        assert hasattr(executor, "resume")
    
    def test_engine_resolution(self):
        """Test that engines can be resolved correctly."""
        from core.workflows.default.engines.registry import resolve_engine
        
        # Test LangGraph engine
        lg_engine = resolve_engine("langgraph")
        assert lg_engine.name == "langgraph"
        assert lg_engine.needs_lazy_factories is True
        
        # Test AutoGen engine
        ag_engine = resolve_engine("autogen")
        assert ag_engine.name == "autogen"
        assert ag_engine.needs_lazy_factories is True
        
        # Test invalid engine
        with pytest.raises(ValueError, match="Unknown engine"):
            resolve_engine("invalid")
    
    def test_prep_function(self):
        """Test the prep function works correctly."""
        from core.workflows.default.prep import prepare_initial_inputs
        
        cfg = {"name": "test_workflow", "agents": {"agent1": {"type": "test"}}}
        inputs = {"user_request": "test request"}
        
        result = prepare_initial_inputs(cfg, inputs, run_id="test-123", goal="test goal")
        
        assert result["run_id"] == "test-123"
        assert result["goal"] == "test goal"
        assert result["workflow_name"] == "test_workflow"
        assert result["workflow_config"] == {"agents": {"agent1": {"type": "test"}}}
        assert result["iteration_count"] == 0
