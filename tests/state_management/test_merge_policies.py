#!/usr/bin/env python3
"""
Test Merge Policies - Tests per-key merge policies and diff application.
"""

import pytest
from core.frameworks.langgraph.utils.merge_policies import (
    apply_diff, 
    get_merge_policies, 
    RSS_MERGE_POLICIES, 
    AGENT_CREATION_MERGE_POLICIES,
    DELETE,
    sweep_ephemeral_keys
)


class TestMergePolicies:
    """Test merge policies functionality."""
    
    def test_replace_policy(self):
        """Test replace policy overwrites existing values."""
        # Arrange
        state = {"key1": "old_value", "key2": "keep_this"}
        diff = {"key1": "new_value"}
        policies = {"key1": "replace"}
        
        # Act
        result = apply_diff(state, diff, policies)
        
        # Assert
        assert result["key1"] == "new_value"
        assert result["key2"] == "keep_this"
    
    def test_dict_merge_policy(self):
        """Test dict_merge policy merges dictionaries."""
        # Arrange
        state = {"summaries": {"article1": "summary1", "article2": "summary2"}}
        diff = {"summaries": {"article3": "summary3", "article1": "updated_summary1"}}
        policies = {"summaries": "dict_merge"}
        
        # Act
        result = apply_diff(state, diff, policies)
        
        # Assert
        expected = {
            "article1": "updated_summary1",  # Updated
            "article2": "summary2",          # Kept
            "article3": "summary3"           # Added
        }
        assert result["summaries"] == expected
    
    def test_list_append_policy(self):
        """Test list_append policy appends to lists."""
        # Arrange
        state = {"notes": ["note1", "note2"]}
        diff = {"notes": ["note3", "note4"]}
        policies = {"notes": "list_append"}
        
        # Act
        result = apply_diff(state, diff, policies)
        
        # Assert
        assert result["notes"] == ["note1", "note2", "note3", "note4"]
    
    def test_delete_policy(self):
        """Test delete policy removes keys."""
        # Arrange
        state = {"keep_this": "value", "delete_this": "value"}
        diff = {"delete_this": DELETE}
        policies = {"delete_this": "delete"}
        
        # Act
        result = apply_diff(state, diff, policies)
        
        # Assert
        assert "delete_this" not in result
        assert result["keep_this"] == "value"
    
    def test_underscore_policy(self):
        """Test underscore policy automatically deletes ephemeral keys."""
        # Arrange
        state = {"normal_key": "value", "_ephemeral_key": "temp_value"}
        diff = {"_ephemeral_key": "new_temp_value"}
        policies = {}  # No explicit policy for _ephemeral_key
        
        # Act
        result = apply_diff(state, diff, policies)
        
        # Assert
        assert "_ephemeral_key" not in result
        assert result["normal_key"] == "value"
    
    def test_rss_merge_policies(self):
        """Test RSS workflow specific merge policies."""
        # Arrange
        state = {
            "rss_entries": [{"id": 1, "title": "old"}],
            "summaries": {"article1": "summary1"},
            "_tee_jobs": ["job1"]
        }
        diff = {
            "rss_entries": [{"id": 2, "title": "new"}],  # Should replace
            "summaries": {"article2": "summary2"},       # Should merge
            "_tee_jobs": ["job2"]                        # Should delete
        }
        
        # Act
        result = apply_diff(state, diff, RSS_MERGE_POLICIES)
        
        # Assert
        assert result["rss_entries"] == [{"id": 2, "title": "new"}]  # Replaced
        assert result["summaries"] == {                               # Merged
            "article1": "summary1",
            "article2": "summary2"
        }
        assert "_tee_jobs" not in result  # Deleted
    
    def test_agent_creation_merge_policies(self):
        """Test Agent Creation workflow specific merge policies."""
        # Arrange
        state = {
            "agent_spec": {"name": "old_agent"},
            "refinement_notes": ["note1"],
            "code": "old_code"
        }
        diff = {
            "agent_spec": {"name": "new_agent"},  # Should replace
            "refinement_notes": ["note2"],        # Should append
            "code": "new_code"                    # Should replace
        }
        
        # Act
        result = apply_diff(state, diff, AGENT_CREATION_MERGE_POLICIES)
        
        # Assert
        assert result["agent_spec"] == {"name": "new_agent"}  # Replaced
        assert result["refinement_notes"] == ["note1", "note2"]  # Appended
        assert result["code"] == "new_code"  # Replaced
    
    def test_sweep_ephemeral_keys(self):
        """Test sweeping of ephemeral keys."""
        # Arrange
        state = {
            "normal_key": "value",
            "_ephemeral1": "temp1",
            "_ephemeral2": "temp2",
            "_whitelisted": "keep_this"  # Should be kept if in policies
        }
        policies = {"_whitelisted": "replace"}  # Whitelist this key
        
        # Act
        result = sweep_ephemeral_keys(state, policies)
        
        # Assert
        assert "normal_key" in result
        assert "_ephemeral1" not in result
        assert "_ephemeral2" not in result
        assert "_whitelisted" in result  # Should be kept
    
    def test_get_merge_policies(self):
        """Test getting merge policies for different workflow types."""
        # Act & Assert
        rss_policies = get_merge_policies("rss")
        assert rss_policies == RSS_MERGE_POLICIES
        
        agent_policies = get_merge_policies("agent_creation")
        assert agent_policies == AGENT_CREATION_MERGE_POLICIES
        
        # Unknown workflow type should return empty dict
        unknown_policies = get_merge_policies("unknown")
        assert unknown_policies == {}
