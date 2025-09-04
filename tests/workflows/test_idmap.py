#!/usr/bin/env python3
"""
Tests for ID mapping utilities.
"""

import pytest
import sys
import os

# Add project root to path for absolute imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from core.workflows.default.idmap import (
    bind_engine_id, 
    get_engine_id, 
    get_all_engine_ids, 
    clear_run
)


class TestIDMapper:
    """Test ID mapping functionality."""
    
    def setup_method(self):
        """Clear state before each test."""
        clear_run("test_run")
    
    def test_bind_and_get_engine_id(self):
        """Test basic binding and retrieval of engine IDs."""
        run_id = "test_run"
        
        # Bind engine IDs
        bind_engine_id(run_id, "langgraph.thread_id", "lg_thread_123")
        bind_engine_id(run_id, "autogen.session_id", "ag_session_456")
        
        # Retrieve engine IDs
        lg_id = get_engine_id(run_id, "langgraph.thread_id")
        ag_id = get_engine_id(run_id, "autogen.session_id")
        
        assert lg_id == "lg_thread_123"
        assert ag_id == "ag_session_456"
    
    def test_get_all_engine_ids(self):
        """Test retrieving all engine IDs for a run."""
        run_id = "test_run"
        
        # Bind multiple engine IDs
        bind_engine_id(run_id, "langgraph.thread_id", "lg_thread_123")
        bind_engine_id(run_id, "autogen.session_id", "ag_session_456")
        bind_engine_id(run_id, "custom.key", "custom_value")
        
        # Get all IDs
        all_ids = get_all_engine_ids(run_id)
        
        assert all_ids["langgraph.thread_id"] == "lg_thread_123"
        assert all_ids["autogen.session_id"] == "ag_session_456"
        assert all_ids["custom.key"] == "custom_value"
        assert len(all_ids) == 3
    
    def test_get_nonexistent_engine_id(self):
        """Test getting non-existent engine ID returns None."""
        run_id = "test_run"
        
        # No IDs bound yet
        result = get_engine_id(run_id, "langgraph.thread_id")
        assert result is None
    
    def test_get_all_engine_ids_empty(self):
        """Test getting all engine IDs for run with none bound."""
        run_id = "test_run"
        
        all_ids = get_all_engine_ids(run_id)
        assert all_ids == {}
    
    def test_clear_run(self):
        """Test clearing all mappings for a specific run."""
        run_id = "test_run"
        
        # Bind some IDs
        bind_engine_id(run_id, "langgraph.thread_id", "lg_thread_123")
        bind_engine_id(run_id, "autogen.session_id", "ag_session_456")
        
        # Verify they exist
        assert get_engine_id(run_id, "langgraph.thread_id") == "lg_thread_123"
        assert get_engine_id(run_id, "autogen.session_id") == "ag_session_456"
        
        # Clear the run
        clear_run(run_id)
        
        # Verify they're gone
        assert get_engine_id(run_id, "langgraph.thread_id") is None
        assert get_engine_id(run_id, "autogen.session_id") is None
        assert get_all_engine_ids(run_id) == {}
    
    def test_multiple_runs_isolated(self):
        """Test that multiple runs have isolated ID mappings."""
        run1 = "test_run_1"
        run2 = "test_run_2"
        
        # Bind IDs to different runs
        bind_engine_id(run1, "langgraph.thread_id", "lg_thread_1")
        bind_engine_id(run2, "langgraph.thread_id", "lg_thread_2")
        
        # Verify isolation
        assert get_engine_id(run1, "langgraph.thread_id") == "lg_thread_1"
        assert get_engine_id(run2, "langgraph.thread_id") == "lg_thread_2"
        
        # Clear one run
        clear_run(run1)
        
        # Other run should be unaffected
        assert get_engine_id(run1, "langgraph.thread_id") is None
        assert get_engine_id(run2, "langgraph.thread_id") == "lg_thread_2"
    
    def test_overwrite_engine_id(self):
        """Test that binding the same key overwrites the previous value."""
        run_id = "test_run"
        
        # Bind initial value
        bind_engine_id(run_id, "langgraph.thread_id", "lg_thread_old")
        
        # Overwrite with new value
        bind_engine_id(run_id, "langgraph.thread_id", "lg_thread_new")
        
        # Should get new value
        result = get_engine_id(run_id, "langgraph.thread_id")
        assert result == "lg_thread_new"
