#!/usr/bin/env python3
"""
Test for the minimal SummarySink

Verifies that the sink correctly aggregates core events and emits a single
workflow_summary when runs complete.
"""

import pytest
import time
from unittest.mock import Mock, patch
from core.tools.logging.sinks.summary_sink import SummarySink


class TestSummarySink:
    """Test the minimal SummarySink functionality"""

    def setup_method(self):
        """Set up test fixtures"""
        self.sink = SummarySink()
        
    def test_initialization(self):
        """Test sink initializes correctly"""
        assert hasattr(self.sink, '_S')
        assert isinstance(self.sink._S, dict)
        assert len(self.sink._S) == 0

    def test_ignores_events_without_session_id(self):
        """Test sink ignores events without session identifiers"""
        event = {"kind": "agent_start", "agent_name": "test_agent"}
        self.sink.handle(event)
        assert len(self.sink._S) == 0

    def test_creates_session_on_first_event(self):
        """Test sink creates session state on first event"""
        event = {"kind": "workflow_start", "session_id": "S1", "framework": "test"}
        self.sink.handle(event)
        
        assert "S1" in self.sink._S
        session = self.sink._S["S1"]
        assert session["session_id"] == "S1"
        assert session["framework"] == "test"
        assert session["started_at"] is not None

    def test_aggregates_agent_events(self):
        """Test sink aggregates agent-related events"""
        session_id = "S1"
        
        # Start workflow
        self.sink.handle({
            "kind": "workflow_start", 
            "session_id": session_id, 
            "framework": "test"
        })
        
        # Add agents
        self.sink.handle({
            "kind": "agent_selected", 
            "session_id": session_id, 
            "agent_name": "Agent1"
        })
        self.sink.handle({
            "kind": "agent_selected", 
            "session_id": session_id, 
            "agent_name": "Agent2"
        })
        
        session = self.sink._S[session_id]
        assert "Agent1" in session["agents"]
        assert "Agent2" in session["agents"]
        assert len(session["agents"]) == 2

    def test_aggregates_llm_responses(self):
        """Test sink aggregates LLM response data"""
        session_id = "S1"
        
        # Start workflow
        self.sink.handle({
            "kind": "workflow_start", 
            "session_id": session_id
        })
        
        # Add LLM responses
        self.sink.handle({
            "kind": "llm_response",
            "session_id": session_id,
            "agent_name": "Agent1",
            "tokens_prompt": 100,
            "tokens_completion": 50,
            "cost_estimate": 0.005
        })
        self.sink.handle({
            "kind": "llm_response",
            "session_id": session_id,
            "agent_name": "Agent2",
            "tokens_prompt": 200,
            "tokens_completion": 100,
            "cost_estimate": 0.010
        })
        
        session = self.sink._S[session_id]
        assert session["llm_calls"] == 2
        assert session["tokens_prompt"] == 300
        assert session["tokens_completion"] == 150
        assert session["cost_estimate"] == 0.015

    def test_emits_summary_on_workflow_end(self):
        """Test sink emits summary when workflow ends"""
        session_id = "S1"
        
        with patch('core.tools.logging.manager.get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # Start workflow
            self.sink.handle({
                "kind": "workflow_start", 
                "session_id": session_id, 
                "framework": "test"
            })
            
            # Add some activity
            self.sink.handle({
                "kind": "agent_selected", 
                "session_id": session_id, 
                "agent_name": "Agent1"
            })
            
            # End workflow
            self.sink.handle({
                "kind": "workflow_end", 
                "session_id": session_id
            })
            
            # Verify summary was emitted
            mock_logger.emit.assert_called_once()
            call_args = mock_logger.emit.call_args
            assert call_args[0][0] == "workflow_summary"
            
            # Verify summary content
            summary = call_args[1]  # kwargs
            assert summary["session_id"] == session_id
            assert summary["framework"] == "test"
            assert "Agent1" in summary["agents"]
            assert summary["llm_calls"] == 0
            assert summary["tokens"]["total"] == 0
            assert summary["cost_estimate"] == 0.0

    def test_emits_summary_on_collaboration_completion(self):
        """Test sink emits summary when collaboration completes"""
        session_id = "S1"
        
        with patch('core.tools.logging.manager.get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # Start collaboration
            self.sink.handle({
                "kind": "collaboration_start", 
                "session_id": session_id, 
                "framework": "autogen"
            })
            
            # Add some activity
            self.sink.handle({
                "kind": "agent_selected", 
                "session_id": session_id, 
                "agent_name": "Agent1"
            })
            
            # Complete collaboration
            self.sink.handle({
                "kind": "collaboration_completion", 
                "session_id": session_id,
                "final_turn": 1
            })
            
            # Verify summary was emitted
            mock_logger.emit.assert_called_once()
            call_args = mock_logger.emit.call_args
            assert call_args[0][0] == "workflow_summary"
            
            # Verify summary content
            summary = call_args[1]  # kwargs
            assert summary["session_id"] == session_id
            assert summary["framework"] == "autogen"
            assert "Agent1" in summary["agents"]

    def test_handles_dual_id_pattern(self):
        """Test sink handles both session_id and workflow_id"""
        workflow_id = "W1"
        
        # Use workflow_id instead of session_id
        self.sink.handle({
            "kind": "workflow_start", 
            "workflow_id": workflow_id, 
            "framework": "langgraph"
        })
        
        # Verify session was created
        assert workflow_id in self.sink._S
        session = self.sink._S[workflow_id]
        assert session["session_id"] == workflow_id
        assert session["framework"] == "langgraph"

    def test_cleans_up_after_summary(self):
        """Test sink cleans up session data after emitting summary"""
        session_id = "S1"
        
        with patch('core.tools.logging.manager.get_logger'):
            # Start and end workflow
            self.sink.handle({
                "kind": "workflow_start", 
                "session_id": session_id
            })
            self.sink.handle({
                "kind": "workflow_end", 
                "session_id": session_id
            })
            
            # Verify session was cleaned up
            assert session_id not in self.sink._S
