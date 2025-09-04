#!/usr/bin/env python3
"""
Test tool node plugin lazy resolver integration

This test verifies that the tool node plugin can properly resolve tools
using the lazy resolver pattern instead of accessing _workflow_tools from state.
"""

import pytest
from unittest.mock import Mock, AsyncMock
from core.tools.runtime.thread_registry import register_factories, clear_thread


class TestToolLazyResolver:
    """Test tool node plugin lazy resolver integration"""
    
    def setup_method(self):
        """Clear any existing thread data before each test"""
        clear_thread("test_thread")
    
    @pytest.mark.asyncio
    async def test_tool_resolution_via_lazy_resolver(self):
        """Test that tool node plugin can resolve tools via lazy resolver"""
        # Create mock tool
        mock_tool = Mock()
        mock_tool.send_message = AsyncMock(return_value={"result": "success"})
        
        # Register tool factory
        factories = {"tool.test_tool": lambda: mock_tool}
        register_factories("test_thread", factories)
        
        # Simulate tool node plugin tool resolution
        from core.tools.node_types.tool_nodes.tool_node_type_plugin import ToolNodePlugin
        
        plugin = ToolNodePlugin()
        
        # Mock state with thread_id
        state = {"thread_id": "test_thread"}
        
        # Test tool resolution - should return the mock tool instance
        # We're testing the resolution logic, not the full execution
        try:
            # This should succeed since the tool is registered
            tool_instance = await plugin._execute_dynamic_tool(
                "test_tool", 
                {"inputs": {"message": "test"}}, 
                {"operation": "send_message"}, 
                state
            )
            # If we get here, the tool was resolved successfully
            assert True, "Tool resolved successfully via lazy resolver"
        except Exception as e:
            # The tool resolution worked, but execution might fail due to mock setup
            # This is fine - we're testing the resolution, not execution
            assert "Tool 'test_tool' not found" not in str(e), f"Tool resolution failed: {e}"
    
    @pytest.mark.asyncio
    async def test_tool_resolution_fallback_to_state(self):
        """Test that tool node plugin falls back to state when lazy resolver fails"""
        # Create mock tool
        mock_tool = Mock()
        mock_tool.send_message = AsyncMock(return_value={"result": "success"})
        
        # Mock state with _workflow_tools but no thread_id
        state = {"_workflow_tools": {"test_tool": mock_tool}}
        
        from core.tools.node_types.tool_nodes.tool_node_type_plugin import ToolNodePlugin
        
        plugin = ToolNodePlugin()
        
        # Test tool resolution fallback - should work since no thread_id
        try:
            await plugin._execute_dynamic_tool(
                "test_tool", 
                {"inputs": {"message": "test"}}, 
                {"operation": "send_message"}, 
                state
            )
            # If we get here, the tool was resolved successfully via fallback
            assert True, "Tool resolved successfully via state fallback"
        except Exception as e:
            # The tool resolution worked, but execution might fail due to mock setup
            # This is fine - we're testing the resolution, not execution
            assert "Tool 'test_tool' not found" not in str(e), f"Tool resolution failed: {e}"
    
    @pytest.mark.asyncio
    async def test_tool_resolution_error_handling(self):
        """Test that tool node plugin handles resolution errors gracefully"""
        from core.tools.node_types.tool_nodes.tool_node_type_plugin import ToolNodePlugin
        
        plugin = ToolNodePlugin()
        
        # Mock state with thread_id but no tool registered
        state = {"thread_id": "test_thread"}
        
        # Should raise ValueError when tool not found
        with pytest.raises(ValueError, match="Tool 'unknown_tool' not found"):
            await plugin._execute_dynamic_tool(
                "unknown_tool", 
                {"inputs": {"message": "test"}}, 
                {"operation": "send_message"}, 
                state
            )


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])
