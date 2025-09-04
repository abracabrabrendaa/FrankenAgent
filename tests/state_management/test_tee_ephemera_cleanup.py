#!/usr/bin/env python3
"""
Test Tee Ephemera Cleanup - Tests that ephemeral keys are swept after tee execution.
"""

import pytest
from unittest.mock import Mock
from core.frameworks.langgraph.core.graph.tee_node import tee_node

pytestmark = pytest.mark.asyncio


class TestTeeEphemeraCleanup:
    """Test tee ephemera cleanup functionality."""
    
    async def test_tee_sweeps_ephemeral_keys_with_effects(self):
        """Test that tee node sweeps ephemeral keys when effects are present."""
        # Arrange
        class TestState:
            def __init__(self):
                self._effects = [{"to": "target", "payload": {}}]
                self._tee_jobs = ["job1"]
                self._tee_next = "next_node"
                self._ephemeral_key = "temp_value"
                self.normal_key = "keep_this"
        
        state = TestState()
        cfg = {}
        
        # Act
        result = await tee_node(state, cfg)
        
        # Assert
        # Check that ephemeral keys were swept
        assert not hasattr(state, '_tee_jobs')
        assert not hasattr(state, '_tee_next')
        assert not hasattr(state, '_ephemeral_key')
        
        # Check that normal keys were preserved
        assert hasattr(state, 'normal_key')
        assert state.normal_key == "keep_this"
    
    async def test_tee_sweeps_ephemeral_keys_without_effects(self):
        """Test that tee node sweeps ephemeral keys even when no effects are present."""
        # Arrange
        class TestState:
            def __init__(self):
                self._ephemeral_key = "temp_value"
                self.normal_key = "keep_this"
        
        state = TestState()
        cfg = {}
        
        # Act
        result = await tee_node(state, cfg)
        
        # Assert
        # Check that ephemeral keys were swept
        assert not hasattr(state, '_ephemeral_key')
        
        # Check that normal keys were preserved
        assert hasattr(state, 'normal_key')
        assert state.normal_key == "keep_this"
    
    async def test_tee_preserves_dunder_keys(self):
        """Test that tee node preserves dunder (double underscore) keys."""
        # Arrange
        class TestState:
            def __init__(self):
                self._ephemeral_key = "temp_value"
                self.__dunder_key__ = "keep_this"
                self.normal_key = "keep_this"
        
        state = TestState()
        cfg = {}
        
        # Act
        result = await tee_node(state, cfg)
        
        # Assert
        # Check that single underscore keys were swept
        assert not hasattr(state, '_ephemeral_key')
        
        # Check that dunder keys were preserved
        assert hasattr(state, '__dunder_key__')
        assert state.__dunder_key__ == "keep_this"
        
        # Check that normal keys were preserved
        assert hasattr(state, 'normal_key')
        assert state.normal_key == "keep_this"
    
    async def test_tee_handles_state_without_dict(self):
        """Test that tee node handles state objects without __dict__ attribute."""
        # Arrange
        state = {"_ephemeral_key": "temp_value", "normal_key": "keep_this"}
        cfg = {}
        
        # Act
        result = await tee_node(state, cfg)
        
        # Assert
        # Should not crash, and state should remain unchanged
        assert state["_ephemeral_key"] == "temp_value"
        assert state["normal_key"] == "keep_this"
    
    async def test_tee_handles_empty_state(self):
        """Test that tee node handles empty state."""
        # Arrange
        class TestState:
            pass
        
        state = TestState()
        cfg = {}
        
        # Act
        result = await tee_node(state, cfg)
        
        # Assert
        # Should not crash
        assert result is not None
    
    async def test_tee_handles_none_cfg(self):
        """Test that tee node handles None config."""
        # Arrange
        class TestState:
            def __init__(self):
                self._ephemeral_key = "temp_value"
                self.normal_key = "keep_this"
        
        state = TestState()
        cfg = None
        
        # Act
        result = await tee_node(state, cfg)
        
        # Assert
        # Check that ephemeral keys were swept
        assert not hasattr(state, '_ephemeral_key')
        
        # Check that normal keys were preserved
        assert hasattr(state, 'normal_key')
        assert state.normal_key == "keep_this"
