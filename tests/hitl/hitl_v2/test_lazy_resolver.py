#!/usr/bin/env python3
"""
Test lazy resolver pattern for HITL workflows

This test verifies that:
1. Factories are registered but instances are not created immediately
2. Instances are created only when resolve() is called
3. Instances are cached after first creation
4. Fresh process can re-bootstrap factories
"""

import pytest
from unittest.mock import Mock, patch
from core.tools.runtime.thread_registry import register_factories, resolve, clear_thread


class TestLazyResolver:
    """Test the lazy resolver pattern"""
    
    def setup_method(self):
        """Clear any existing thread data before each test"""
        clear_thread("test_thread")
    
    def test_register_factories(self):
        """Test that factories can be registered"""
        # Create mock factories
        mock_agent_factory = Mock(return_value="agent_instance")
        mock_tool_factory = Mock(return_value="tool_instance")
        
        factories = {
            "agent.main": mock_agent_factory,
            "tool.web": mock_tool_factory
        }
        
        # Register factories
        register_factories("test_thread", factories)
        
        # Verify factories are registered but not called yet
        mock_agent_factory.assert_not_called()
        mock_tool_factory.assert_not_called()
    
    def test_resolve_lazy_creation(self):
        """Test that instances are created only when resolve() is called"""
        # Create mock factory that tracks calls
        call_count = 0
        def agent_factory():
            nonlocal call_count
            call_count += 1
            return f"agent_{call_count}"
        
        factories = {"agent.main": agent_factory}
        register_factories("test_thread", factories)
        
        # First resolve should create instance
        instance1 = resolve("test_thread", "agent.main")
        assert instance1 == "agent_1"
        assert call_count == 1
        
        # Second resolve should return cached instance
        instance2 = resolve("test_thread", "agent.main")
        assert instance2 == "agent_1"  # Same instance
        assert call_count == 1  # Factory not called again
    
    def test_resolve_unknown_key(self):
        """Test that resolve() raises KeyError for unknown keys"""
        factories = {"agent.main": Mock()}
        register_factories("test_thread", factories)
        
        with pytest.raises(KeyError, match="Unknown dependency 'agent.unknown'"):
            resolve("test_thread", "agent.unknown")
    
    def test_resolve_unregistered_thread(self):
        """Test that resolve() raises RuntimeError for unregistered threads"""
        with pytest.raises(RuntimeError, match="No resolver registered for thread_id=unknown_thread"):
            resolve("unknown_thread", "agent.main")
    
    def test_fresh_bootstrap_simulation(self):
        """Test that fresh process can re-bootstrap factories (simulating resume)"""
        # First bootstrap
        call_count = 0
        def agent_factory():
            nonlocal call_count
            call_count += 1
            return f"agent_{call_count}"
        
        factories1 = {"agent.main": agent_factory}
        register_factories("test_thread", factories1)
        
        # First resolve
        instance1 = resolve("test_thread", "agent.main")
        assert instance1 == "agent_1"
        assert call_count == 1
        
        # Simulate fresh process (clear and re-register)
        clear_thread("test_thread")
        
        # Re-bootstrap with new factory
        call_count = 0
        def agent_factory2():
            nonlocal call_count
            call_count += 1
            return f"agent_v2_{call_count}"
        
        factories2 = {"agent.main": agent_factory2}
        register_factories("test_thread", factories2)
        
        # Resolve should create new instance
        instance2 = resolve("test_thread", "agent.main")
        assert instance2 == "agent_v2_1"
        assert call_count == 1
        
        # Should be different from first instance
        assert instance1 != instance2
    
    def test_multiple_dependencies(self):
        """Test resolving multiple different dependencies"""
        # Create factories for different types
        agent_factory = Mock(return_value="agent_instance")
        tool_factory = Mock(return_value="tool_instance")
        plugin_factory = Mock(return_value="plugin_instance")
        
        factories = {
            "agent.main": agent_factory,
            "tool.web": tool_factory,
            "plugins": plugin_factory
        }
        
        register_factories("test_thread", factories)
        
        # Resolve all dependencies
        agent = resolve("test_thread", "agent.main")
        tool = resolve("test_thread", "tool.web")
        plugins = resolve("test_thread", "plugins")
        
        # Verify all were created
        assert agent == "agent_instance"
        assert tool == "tool_instance"
        assert plugins == "plugin_instance"
        
        # Verify each factory was called exactly once
        agent_factory.assert_called_once()
        tool_factory.assert_called_once()
        plugin_factory.assert_called_once()


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])
