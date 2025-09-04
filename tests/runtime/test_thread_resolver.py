#!/usr/bin/env python3
"""
Tests for enhanced thread resolver with lazy factories.
"""

import pytest
import sys
import os

# Add project root to path for absolute imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from core.tools.runtime.thread_registry import (
    register_factories, 
    resolve, 
    get_factory_count, 
    get_cache_stats,
    clear_thread
)


class TestThreadResolver:
    """Test thread resolver functionality."""
    
    def setup_method(self):
        """Clear state before each test."""
        clear_thread("test_thread")
    
    def test_register_and_resolve_factories(self):
        """Test basic factory registration and resolution."""
        thread_id = "test_thread"
        
        # Create test factories
        factories = {
            "agent.main": lambda: "main_agent",
            "tool.web": lambda: "web_tool"
        }
        
        register_factories(thread_id, factories)
        
        # Resolve instances
        agent = resolve(thread_id, "agent.main")
        tool = resolve(thread_id, "tool.web")
        
        assert agent == "main_agent"
        assert tool == "web_tool"
    
    def test_lazy_instantiation(self):
        """Test that factories are only called when needed."""
        thread_id = "test_thread"
        call_count = 0
        
        def factory():
            nonlocal call_count
            call_count += 1
            return f"instance_{call_count}"
        
        factories = {"test.factory": factory}
        register_factories(thread_id, factories)
        
        # Factory not called yet
        assert call_count == 0
        
        # First call
        instance1 = resolve(thread_id, "test.factory")
        assert call_count == 1
        assert instance1 == "instance_1"
        
        # Second call - should use cache
        instance2 = resolve(thread_id, "test.factory")
        assert call_count == 1  # Still 1, not 2
        assert instance2 == "instance_1"  # Same instance
    
    def test_memoization(self):
        """Test that resolved instances are cached."""
        thread_id = "test_thread"
        
        factories = {"test.factory": lambda: object()}  # New object each time
        register_factories(thread_id, factories)
        
        # Resolve twice
        instance1 = resolve(thread_id, "test.factory")
        instance2 = resolve(thread_id, "test.factory")
        
        # Should be the same object (memoized)
        assert instance1 is instance2
    
    def test_factory_count(self):
        """Test factory count tracking."""
        thread_id = "test_thread"
        
        assert get_factory_count(thread_id) == 0
        
        factories = {"agent.1": lambda: None, "agent.2": lambda: None}
        register_factories(thread_id, factories)
        
        assert get_factory_count(thread_id) == 2
    
    def test_cache_stats(self):
        """Test cache statistics."""
        thread_id = "test_thread"
        
        factories = {"agent.1": lambda: "agent1", "agent.2": lambda: "agent2"}
        register_factories(thread_id, factories)
        
        # Initial stats
        stats = get_cache_stats(thread_id)
        assert stats["cached"] == 0
        assert stats["total_factories"] == 2
        assert stats["resolved_keys"] == []
        
        # Resolve one factory
        resolve(thread_id, "agent.1")
        
        # Updated stats
        stats = get_cache_stats(thread_id)
        assert stats["cached"] == 1
        assert stats["total_factories"] == 2
        assert stats["resolved_keys"] == ["agent.1"]
    
    def test_resolve_unknown_key(self):
        """Test error when resolving unknown key."""
        thread_id = "test_thread"
        factories = {"known.key": lambda: "value"}
        register_factories(thread_id, factories)
        
        with pytest.raises(KeyError, match="Unknown dependency"):
            resolve(thread_id, "unknown.key")
    
    def test_resolve_unregistered_thread(self):
        """Test error when resolving from unregistered thread."""
        with pytest.raises(RuntimeError, match="No resolver registered"):
            resolve("unregistered", "any.key")
    
    def test_clear_thread(self):
        """Test thread cleanup."""
        thread_id = "test_thread"
        factories = {"test.factory": lambda: "value"}
        register_factories(thread_id, factories)
        
        # Resolve to populate cache
        resolve(thread_id, "test.factory")
        
        # Verify populated
        assert get_factory_count(thread_id) == 1
        assert get_cache_stats(thread_id)["cached"] == 1
        
        # Clear
        clear_thread(thread_id)
        
        # Verify cleared
        with pytest.raises(RuntimeError):
            resolve(thread_id, "test.factory")
