#!/usr/bin/env python3
"""
Tests for AutoGen engine adapter.
"""

import pytest
import sys
import os

# Add project root to path for absolute imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from core.workflows.default.engines.autogen_engine import AutoGenEngine


class TestAutoGenEngine:
    """Test AutoGen engine functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.engine = AutoGenEngine()
    
    def test_name_property(self):
        """Test that engine has correct name."""
        assert self.engine.name == "autogen"
    
    def test_needs_lazy_factories(self):
        """Test that AutoGen engine requires lazy factories."""
        assert self.engine.needs_lazy_factories is True
    
    def test_compile_valid_config(self):
        """Test compilation with valid autogen configuration."""
        cfg = {
            "autogen": {
                "pattern": "groupchat",
                "participants": ["user", "assistant"],
                "max_turns": 5
            }
        }
        
        result = self.engine.compile(cfg)
        
        assert "cfg" in result
        assert "pattern" in result
        assert "participants" in result
        assert "max_turns" in result
        assert result["pattern"] == "groupchat"
        assert result["participants"] == ["user", "assistant"]
        assert result["max_turns"] == 5
    
    def test_compile_missing_pattern(self):
        """Test that missing pattern is rejected."""
        cfg = {
            "autogen": {
                "participants": ["user", "assistant"]
            }
        }
        
        with pytest.raises(ValueError, match="autogen.pattern required"):
            self.engine.compile(cfg)
    
    def test_compile_missing_participants(self):
        """Test that missing participants is rejected."""
        cfg = {
            "autogen": {
                "pattern": "groupchat"
            }
        }
        
        with pytest.raises(ValueError, match="autogen.participants required"):
            self.engine.compile(cfg)
    
    def test_compile_no_autogen_section(self):
        """Test that missing autogen section is rejected."""
        cfg = {}
        
        with pytest.raises(ValueError, match="autogen.pattern required"):
            self.engine.compile(cfg)


# Integration test for engine creation
class TestAutoGenEngineIntegration:
    """Integration tests for AutoGen engine."""
    
    def test_engine_creation(self):
        """Test that engine can be instantiated."""
        engine = AutoGenEngine()
        assert isinstance(engine, AutoGenEngine)
        assert engine.name == "autogen"
        assert engine.needs_lazy_factories is True
