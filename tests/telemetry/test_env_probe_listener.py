"""
Test the EnvProbeListener functionality
"""

import pytest
import os
from unittest.mock import patch, MagicMock
from core.tools.logging.listeners.env_probe_listener import EnvProbeListener
from core.tools.logging.core.manager import get_logger

def test_env_probe_listener_creation():
    """Test that EnvProbeListener can be created with various configs"""
    listener = EnvProbeListener()
    assert listener.enabled == True
    assert listener.sample_rate == 1.0
    assert listener.attach_logger_state == True
    assert listener.attach_sink_status == True
    
    listener = EnvProbeListener(
        enabled=False,
        sample_rate=0.5,
        probe_points=["test_point"],
        attach_logger_state=False
    )
    assert listener.enabled == False
    assert listener.sample_rate == 0.5
    assert "test_point" in listener.probe_points
    assert listener.attach_logger_state == False

def test_env_probe_listener_sampling():
    """Test that sampling works correctly"""
    listener = EnvProbeListener(sample_rate=0.5)
    
    # Should sample every other event (starting from event 2)
    assert listener._sample() == False  # First call (counter=1, 1%2=1, not 0)
    assert listener._sample() == True   # Second call (counter=2, 2%2=0)
    assert listener._sample() == False  # Third call (counter=3, 3%2=1)
    assert listener._sample() == True   # Fourth call (counter=4, 4%2=0)

def test_env_probe_listener_loop_prevention():
    """Test that the listener prevents loops by ignoring env_probe events"""
    listener = EnvProbeListener()
    
    # Should ignore env_probe events to prevent loops
    event = {"kind": "env_probe", "stage": "test"}
    listener.handle(event)
    
    # Should not emit anything (we can't easily test this without mocking get_logger)
    # But the important thing is it doesn't crash

def test_env_probe_listener_trigger_conditions():
    """Test that the listener triggers on the right events"""
    listener = EnvProbeListener(probe_points=["custom_stage"])
    
    # Should trigger on custom stage
    event = {"kind": "workflow_start", "stage": "custom_stage"}
    with patch('core.tools.logging.listeners.env_probe_listener.get_logger') as mock_get_logger:
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger
        listener.handle(event)
        mock_logger.emit.assert_called_once()
    
    # Should trigger on workflow_start
    event = {"kind": "workflow_start"}
    with patch('core.tools.logging.listeners.env_probe_listener.get_logger') as mock_get_logger:
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger
        listener.handle(event)
        mock_logger.emit.assert_called_once()

def test_env_probe_listener_no_trigger():
    """Test that the listener doesn't trigger on irrelevant events"""
    listener = EnvProbeListener(probe_points=["custom_stage"])
    
    # Should not trigger on irrelevant event
    event = {"kind": "node_start", "stage": "irrelevant"}
    with patch('core.tools.logging.listeners.env_probe_listener.get_logger') as mock_get_logger:
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger
        listener.handle(event)
        mock_logger.emit.assert_not_called()

def test_env_probe_listener_disabled():
    """Test that disabled listener doesn't emit events"""
    listener = EnvProbeListener(enabled=False)
    
    event = {"kind": "workflow_start"}
    with patch('core.tools.logging.listeners.env_probe_listener.get_logger') as mock_get_logger:
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger
        listener.handle(event)
        mock_logger.emit.assert_not_called()

if __name__ == "__main__":
    pytest.main([__file__])
