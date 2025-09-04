#!/usr/bin/env python3
"""
Tests for HITL wrapper functionality.
"""

import pytest
import asyncio
import sys
import os

# Add project root to path for absolute imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from core.tools.utilities.hitl_wrapper import with_hitl


class TestHITLWrapper:
    """Test HITL wrapper functionality."""
    
    @pytest.mark.asyncio
    async def test_no_hitl_returns_base_function(self):
        """Test that when HITL is disabled, base function is returned unchanged."""
        async def base_function(state):
            return {"result": "test"}
        
        node_config = {"config": {"hitl": {"enabled": False}}}
        
        wrapped = with_hitl("test_node", node_config, base_function)
        
        # Should be the same function object
        assert wrapped is base_function
    
    @pytest.mark.asyncio
    async def test_pre_mode_pause(self):
        """Test pre-execution pause mode."""
        async def base_function(state):
            return {"result": "test"}
        
        node_config = {
            "config": {
                "hitl": {
                    "enabled": True,
                    "mode": "pre",
                    "artifact_key": "output"
                }
            }
        }
        
        wrapped = with_hitl("test_node", node_config, base_function)
        
        # Test state
        state = {"run_id": "test_run", "user_request": "test"}
        
        # Execute wrapped function
        result = await wrapped(state)
        
        assert result["result"] == "test"
    
    @pytest.mark.asyncio
    async def test_post_mode_pause(self):
        """Test post-execution pause mode."""
        async def base_function(state):
            state["output"] = {"text": "original"}
            return {"result": "test"}
        
        node_config = {
            "config": {
                "hitl": {
                    "enabled": True,
                    "mode": "post",
                    "artifact_key": "output"
                }
            }
        }
        
        wrapped = with_hitl("test_node", node_config, base_function)
        
        # Test state
        state = {"run_id": "test_run", "user_request": "test"}
        
        # Execute wrapped function
        result = await wrapped(state)
        
        assert result["result"] == "test"
        assert "output" in state
    
    @pytest.mark.asyncio
    async def test_edit_application_dict(self):
        """Test applying edits to dictionary artifacts."""
        from core.tools.utilities.hitl_wrapper import _apply_edits
        
        artifact = {"text": "original", "count": 1}
        edits = {"text": "edited", "count": 2}
        
        result = _apply_edits(artifact, edits)
        
        assert result["text"] == "edited"
        assert result["count"] == 2
        assert result is not artifact  # Should be a copy
    
    @pytest.mark.asyncio
    async def test_edit_application_string(self):
        """Test applying string edits."""
        from core.tools.utilities.hitl_wrapper import _apply_edits
        
        artifact = "original text"
        edits = "edited text"
        
        result = _apply_edits(artifact, edits)
        
        assert result == "edited text"
    
    @pytest.mark.asyncio
    async def test_edit_application_other_types(self):
        """Test applying edits to other types."""
        from core.tools.utilities.hitl_wrapper import _apply_edits
        
        artifact = ["original", "list"]
        edits = ["new", "list"]
        
        result = _apply_edits(artifact, edits)
        
        assert result == ["new", "list"]
    
    @pytest.mark.asyncio
    async def test_state_preview_creation(self):
        """Test state preview creation."""
        from core.tools.utilities.hitl_wrapper import _create_state_preview
        
        state = {
            "user_request": "test request",
            "goal": "test goal",
            "workflow_context": {"step": 1},
            "iteration_count": 0,
            "unsafe_object": object()  # Should be filtered out
        }
        
        preview = _create_state_preview(state)
        
        assert "user_request" in preview
        assert "goal" in preview
        assert "workflow_context" in preview
        assert "iteration_count" in preview
        assert "unsafe_object" not in preview
    
    @pytest.mark.asyncio
    async def test_result_preview_creation(self):
        """Test result preview creation."""
        from core.tools.utilities.hitl_wrapper import _create_result_preview
        
        result = {"output": "test result", "metadata": {"type": "test"}}
        
        preview = _create_result_preview(result)
        
        assert preview == result  # For now, returns as-is


# Integration test for full HITL flow
class TestHITLIntegration:
    """Integration tests for HITL wrapper."""
    
    @pytest.mark.asyncio
    async def test_hitl_wrapper_creation(self):
        """Test that HITL wrapper can be created."""
        async def base_function(state):
            return {"result": "test"}
        
        node_config = {
            "config": {
                "hitl": {
                    "enabled": True,
                    "mode": "post",
                    "artifact_key": "output"
                }
            }
        }
        
        wrapped = with_hitl("test_node", node_config, base_function)
        
        # Should be a different function object
        assert wrapped is not base_function
        assert callable(wrapped)
