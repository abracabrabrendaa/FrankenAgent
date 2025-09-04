"""
Test the new configuration structure with proper validation and normalization.
"""

import pytest
from core.workflows.default.config_models import WorkflowNode, WorkflowEdge
from core.workflows.default.normalize import normalize_config


def test_flat_and_nested_equivalence():
    """Test that flat and nested configs produce equivalent results."""
    flat = {
        "engine": "langgraph",
        "db_path": "x.sqlite",
        "nodes": [{"name": "n1", "config": {"test": True}}],
        "edges": [{"from": "n1", "to": "n2", "condition": "always"}]
    }
    
    nested = {
        "engine": "langgraph",
        "langgraph": {
            "db_path": "x.sqlite",
            "nodes": [{"name": "n1", "config": {"test": True}}],
            "edges": [{"from": "n1", "to": "n2", "condition": "always"}]
        }
    }
    
    c1 = normalize_config(flat)
    c2 = normalize_config(nested)
    
    # Both should have the same content
    assert [n.name for n in c1.iter_nodes()] == [n.name for n in c2.iter_nodes()]
    assert c1.langgraph.db_path == c2.langgraph.db_path
    assert c1.source_format == "flat"
    assert c2.source_format == "nested"


def test_unknown_node_keys_raise():
    """Test that unknown node keys cause validation errors."""
    bad = {
        "engine": "langgraph",
        "langgraph": {
            "db_path": "x.sqlite",
            "nodes": [{"name": "n1", "artifcat_key": "typo"}]
        }
    }
    
    with pytest.raises(ValueError, match="Unknown node keys"):
        normalize_config(bad)


def test_missing_required_fields_raise():
    """Test that missing required fields cause validation errors."""
    bad = {
        "engine": "langgraph",
        "langgraph": {
            "db_path": "x.sqlite",
            "nodes": [{"config": {"test": True}}]  # Missing name
        }
    }
    
    with pytest.raises(ValueError, match="missing required 'name'"):
        normalize_config(bad)


def test_edge_format_conversion():
    """Test that both 'from'/'to' and 'source'/'target' edge formats work."""
    config1 = {
        "engine": "langgraph",
        "db_path": "x.sqlite",
        "nodes": [{"name": "n1"}],
        "edges": [{"from": "n1", "to": "n2", "condition": "always"}]
    }
    
    config2 = {
        "engine": "langgraph",
        "db_path": "x.sqlite",
        "nodes": [{"name": "n1"}],
        "edges": [{"source": "n1", "target": "n2", "condition": "always"}]
    }
    
    c1 = normalize_config(config1)
    c2 = normalize_config(config2)
    
    # Both should produce the same edge objects
    edges1 = list(c1.iter_edges())
    edges2 = list(c2.iter_edges())
    
    assert len(edges1) == 1
    assert len(edges2) == 1
    assert edges1[0].source == edges2[0].source
    assert edges1[0].target == edges2[0].target


def test_autogen_config_normalization():
    """Test AutoGen config normalization."""
    config = {
        "engine": "autogen",
        "autogen": {
            "pattern": "round_robin",
            "participants": [
                {"role": "agent1", "params": {"name": "Agent 1"}},
                {"role": "agent2", "params": {"name": "Agent 2"}}
            ],
            "max_turns": 5
        }
    }
    
    result = normalize_config(config)
    
    assert result.engine == "autogen"
    assert result.source_format == "nested"
    assert result.autogen.pattern == "round_robin"
    assert result.autogen.max_turns == 5
    assert len(result.autogen.participants) == 2
    assert result.autogen.raw == config["autogen"]


def test_immutability():
    """Test that config objects are immutable."""
    config = normalize_config({
        "engine": "langgraph",
        "db_path": "x.sqlite",
        "nodes": [{"name": "n1"}],
        "edges": [{"from": "n1", "to": "n2"}]
    })
    
    # Should not be able to modify frozen objects
    with pytest.raises(Exception):  # dataclasses.FrozenInstanceError
        config.name = "modified"
    
    with pytest.raises(Exception):
        config.langgraph.db_path = "modified.sqlite"
    
    with pytest.raises(Exception):
        list(config.iter_nodes())[0].name = "modified"
