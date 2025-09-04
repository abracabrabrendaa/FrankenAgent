#!/usr/bin/env python3
"""
Test Allow-List Enforcement - Tests that nodes cannot emit undeclared keys.
"""

import pytest
from unittest.mock import Mock
from core.frameworks.langgraph.node_types.base.universal_utilities_mixin import UniversalUtilitiesMixin
from core.workflows.main.utils.workflow_config import WorkflowNode


class TestAllowListEnforcement:
    """Test allow-list enforcement functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mixin = UniversalUtilitiesMixin()
    
    def test_allow_list_enforcement_valid_keys(self):
        """Test that declared keys are allowed."""
        # Arrange
        node_config = Mock(spec=WorkflowNode)
        node_config.name = "test_node"
        node_config.outputs = ["allowed_key1", "allowed_key2"]
        
        result = {
            "allowed_key1": "value1",
            "allowed_key2": "value2"
        }
        state = {}
        
        # Act
        processed_result = self.mixin._apply_allow_list_check(node_config, result)
        
        # Assert
        assert processed_result == result
    
    def test_allow_list_enforcement_undeclared_keys(self):
        """Test that undeclared keys are rejected."""
        # Arrange
        node_config = Mock(spec=WorkflowNode)
        node_config.name = "test_node"
        node_config.outputs = ["allowed_key"]
        
        result = {
            "allowed_key": "value1",
            "undeclared_key": "value2"  # This should cause an error
        }
        state = {}
        
        # Act & Assert
        with pytest.raises(RuntimeError) as exc_info:
            self.mixin._apply_allow_list_check(node_config, result)
        
        assert "test_node" in str(exc_info.value)
        assert "undeclared_key" in str(exc_info.value)
    
    def test_allow_list_enforcement_no_outputs_declared(self):
        """Test that nodes with no declared outputs cannot emit any keys."""
        # Arrange
        node_config = Mock(spec=WorkflowNode)
        node_config.name = "test_node"
        node_config.outputs = []  # No outputs declared
        
        result = {
            "any_key": "value"  # This should cause an error
        }
        state = {}
        
        # Act & Assert
        with pytest.raises(RuntimeError) as exc_info:
            self.mixin._apply_allow_list_check(node_config, result)
        
        assert "test_node" in str(exc_info.value)
        assert "any_key" in str(exc_info.value)
    
    def test_allow_list_enforcement_none_outputs(self):
        """Test that nodes with None outputs cannot emit any keys."""
        # Arrange
        node_config = Mock(spec=WorkflowNode)
        node_config.name = "test_node"
        node_config.outputs = None  # None outputs
        
        result = {
            "any_key": "value"  # This should cause an error
        }
        state = {}
        
        # Act & Assert
        with pytest.raises(RuntimeError) as exc_info:
            self.mixin._apply_allow_list_check(node_config, result)
        
        assert "test_node" in str(exc_info.value)
        assert "any_key" in str(exc_info.value)
    
    def test_allow_list_enforcement_multiple_undeclared_keys(self):
        """Test that multiple undeclared keys are all reported."""
        # Arrange
        node_config = Mock(spec=WorkflowNode)
        node_config.name = "test_node"
        node_config.outputs = ["allowed_key"]
        
        result = {
            "allowed_key": "value1",
            "undeclared_key1": "value2",
            "undeclared_key2": "value3"
        }
        state = {}
        
        # Act & Assert
        with pytest.raises(RuntimeError) as exc_info:
            self.mixin._apply_allow_list_check(node_config, result)
        
        error_msg = str(exc_info.value)
        assert "test_node" in error_msg
        assert "undeclared_key1" in error_msg
        assert "undeclared_key2" in error_msg
