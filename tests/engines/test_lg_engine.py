#!/usr/bin/env python3
"""
Tests for LangGraph engine adapter.
"""

import pytest
import asyncio
import sys
import os

# Add project root to path for absolute imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from core.workflows.default.engines.lg_engine import LangGraphEngine


class TestLangGraphEngine:
    """Test LangGraph engine functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.engine = LangGraphEngine()
    
    def test_needs_lazy_factories(self):
        """Test that LangGraph engine requires lazy factories."""
        assert self.engine.needs_lazy_factories is True
    
    def test_compile_valid_config(self):
        """Test compilation with valid file-backed db_path."""
        cfg = {
            "langgraph": {
                "db_path": "test_workflow.db"
            }
        }
        
        result = self.engine.compile(cfg)
        
        assert "cfg" in result
        assert "db_path" in result
        assert result["db_path"] == "test_workflow.db"
    
    def test_compile_memory_db_rejected(self):
        """Test that :memory: db_path is rejected."""
        cfg = {
            "langgraph": {
                "db_path": ":memory:"
            }
        }
        
        with pytest.raises(ValueError, match="file-backed.*db_path"):
            self.engine.compile(cfg)
    
    def test_compile_missing_db_path(self):
        """Test that missing db_path is rejected."""
        cfg = {
            "langgraph": {}
        }
        
        with pytest.raises(ValueError, match="file-backed.*db_path"):
            self.engine.compile(cfg)
    
    def test_compile_no_langgraph_section(self):
        """Test that missing langgraph section is rejected."""
        cfg = {}
        
        with pytest.raises(ValueError, match="file-backed.*db_path"):
            self.engine.compile(cfg)


# Mock test for start→pause→resume (requires actual LangGraph setup)
class TestLangGraphEngineIntegration:
    """Integration tests for LangGraph engine (requires mock setup)."""
    
    def test_engine_creation(self):
        """Test that engine can be instantiated."""
        engine = LangGraphEngine()
        assert isinstance(engine, LangGraphEngine)
        assert engine.needs_lazy_factories is True
