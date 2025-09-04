"""
Tests for the lightweight validation module
"""

import pytest
from core.tools.logging.validation import validate_summary_event


class TestValidation:
    """Test the validation module"""

    def test_valid_workflow_start(self):
        """Test valid workflow_start event"""
        event = {
            "kind": "workflow_start",
            "workflow_id": "test_001",
            "framework": "langgraph"
        }
        # Should not raise
        validate_summary_event(event)

    def test_valid_collaboration_start(self):
        """Test valid collaboration_start event"""
        event = {
            "kind": "collaboration_start",
            "session_id": "collab_001",
            "pattern_type": "round_robin"
        }
        # Should not raise
        validate_summary_event(event)

    def test_valid_llm_response(self):
        """Test valid llm_response event"""
        event = {
            "kind": "llm_response",
            "session_id": "test_001",
            "agent_name": "test_agent",
            "tokens_prompt": 100,
            "tokens_completion": 50,
            "cost_estimate": 0.002
        }
        # Should not raise
        validate_summary_event(event)

    def test_missing_session_id_raises_error(self):
        """Test that missing session_id raises error for summary events"""
        event = {
            "kind": "workflow_start",
            "workflow_name": "test"
        }
        with pytest.raises(AssertionError, match="session_id, workflow_id, or collaboration_id required"):
            validate_summary_event(event)

    def test_invalid_token_types_raises_error(self):
        """Test that invalid token types raise error for llm_response"""
        event = {
            "kind": "llm_response",
            "session_id": "test_001",
            "tokens_prompt": "invalid",  # Should be int
            "tokens_completion": 50,
            "cost_estimate": 0.002
        }
        with pytest.raises(ValueError):
            validate_summary_event(event)

    def test_missing_agent_name_raises_error(self):
        """Test that missing agent_name raises error for agent events"""
        event = {
            "kind": "agent_start",
            "session_id": "test_001"
            # Missing agent_name
        }
        with pytest.raises(AssertionError, match="agent_name or agent required"):
            validate_summary_event(event)

    def test_non_summary_events_ignored(self):
        """Test that non-summary events are not validated"""
        event = {
            "kind": "debug",
            "message": "debug info"
            # No session_id, but should not raise
        }
        # Should not raise
        validate_summary_event(event)
