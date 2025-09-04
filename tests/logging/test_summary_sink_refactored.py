#!/usr/bin/env python3
"""
Test for the refactored SummarySink with policy-driven architecture

Verifies that the new system correctly:
- Selects appropriate policies for different frameworks
- Aggregates data using the RunAgg class
- Emits summaries in the correct format
- Handles framework-specific features (turns/nodes)
"""

import pytest
import time
from unittest.mock import Mock, patch
from core.tools.logging.sinks.summary_sink import SummarySink
from core.tools.logging.sinks.aggregator import RunAgg


class TestRefactoredSummarySink:
    """Test the refactored SummarySink functionality"""

    def setup_method(self):
        """Set up test fixtures"""
        self.sink = SummarySink()
        
    def test_initialization(self):
        """Test sink initializes correctly with new structure"""
        assert hasattr(self.sink, '_runs')
        assert isinstance(self.sink._runs, dict)
        assert len(self.sink._runs) == 0
        assert hasattr(self.sink, '_policies')
        
    def test_ignores_events_without_session_id(self):
        """Test sink ignores events without session identifiers"""
        event = {"kind": "agent_start", "agent_name": "test_agent"}
        self.sink.handle(event)
        assert len(self.sink._runs) == 0

    def test_creates_session_on_workflow_start(self):
        """Test sink creates session state on workflow start"""
        event = {"kind": "workflow_start", "workflow_id": "W1", "workflow_name": "test_workflow"}
        self.sink.handle(event)
        
        assert "W1" in self.sink._runs
        run = self.sink._runs["W1"]
        assert isinstance(run, RunAgg)
        assert run.id == "W1"
        assert run.workflow_name == "test_workflow"
        assert run.framework == "langgraph"  # Detected by policy
        assert run.started_at is not None

    def test_creates_session_on_collaboration_start(self):
        """Test sink creates session state on collaboration start"""
        event = {"kind": "collaboration_start", "session_id": "S1", "workflow_name": "test_collab"}
        self.sink.handle(event)
        
        assert "S1" in self.sink._runs
        run = self.sink._runs["S1"]
        assert isinstance(run, RunAgg)
        assert run.id == "S1"
        assert run.workflow_name == "test_collab"
        assert run.framework == "autogen"  # Detected by policy
        assert run.started_at is not None

    def test_aggregates_llm_responses(self):
        """Test sink aggregates LLM response data correctly"""
        session_id = "S1"
        
        # Start collaboration
        self.sink.handle({
            "kind": "collaboration_start", 
            "session_id": session_id
        })
        
        # Add LLM responses
        self.sink.handle({
            "kind": "llm_response",
            "session_id": session_id,
            "agent_name": "Agent1",
            "tokens_prompt": 100,
            "tokens_completion": 50,
            "cost_estimate": 0.005,
            "status": "success"  # Final response
        })
        self.sink.handle({
            "kind": "llm_response",
            "session_id": session_id,
            "agent_name": "Agent2",
            "tokens_prompt": 200,
            "tokens_completion": 100,
            "cost_estimate": 0.010,
            "status": "success"  # Final response
        })
        
        run = self.sink._runs[session_id]
        assert run.totals["llm_calls"] == 2
        assert run.totals["tokens_prompt"] == 300
        assert run.totals["tokens_completion"] == 150
        assert run.totals["cost"] == 0.015
        
        # Check per-agent data
        assert "Agent1" in run.agents
        assert "Agent2" in run.agents
        assert run.agents["Agent1"]["llm_calls"] == 1
        assert run.agents["Agent2"]["llm_calls"] == 1

    def test_ignores_streaming_llm_responses(self):
        """Test sink ignores streaming LLM responses (Autogen only)"""
        session_id = "S1"
        
        # Start collaboration
        self.sink.handle({
            "kind": "collaboration_start", 
            "session_id": session_id
        })
        
        # Add streaming response (should be ignored)
        self.sink.handle({
            "kind": "llm_response",
            "session_id": session_id,
            "agent_name": "Agent1",
            "tokens_prompt": 100,
            "tokens_completion": 50,
            "status": "streaming"  # Streaming response
        })
        
        # Add final response (should be counted)
        self.sink.handle({
            "kind": "llm_response",
            "session_id": session_id,
            "agent_name": "Agent1",
            "tokens_prompt": 100,
            "tokens_completion": 50,
            "status": "success"  # Final response
        })
        
        run = self.sink._runs[session_id]
        assert run.totals["llm_calls"] == 1  # Only final response counted
        assert run.totals["tokens_prompt"] == 100
        assert run.totals["tokens_completion"] == 50

    def test_tracks_autogen_turns(self):
        """Test sink tracks turn numbers for Autogen"""
        session_id = "S1"
        
        # Start collaboration
        self.sink.handle({
            "kind": "collaboration_start", 
            "session_id": session_id
        })
        
        # Add turn events
        self.sink.handle({
            "kind": "agent_message",
            "session_id": session_id,
            "turn_number": 1
        })
        self.sink.handle({
            "kind": "agent_message",
            "session_id": session_id,
            "turn_number": 3
        })
        
        run = self.sink._runs[session_id]
        assert run.max_turn == 3  # Should track highest turn

    def test_tracks_langgraph_nodes(self):
        """Test sink tracks node names for LangGraph"""
        workflow_id = "W1"
        
        # Start workflow
        self.sink.handle({
            "kind": "workflow_start", 
            "workflow_id": workflow_id
        })
        
        # Add node events
        self.sink.handle({
            "kind": "node_start",
            "workflow_id": workflow_id,
            "node_name": "analyze_data"
        })
        self.sink.handle({
            "kind": "node_end",
            "workflow_id": workflow_id,
            "node_name": "generate_report"
        })
        
        run = self.sink._runs[workflow_id]
        assert "analyze_data" in run.node_names
        assert "generate_report" in run.node_names
        assert len(run.node_names) == 2

    def test_emits_summary_on_workflow_end(self):
        """Test sink emits summary when workflow ends"""
        workflow_id = "W1"
        
        with patch('core.tools.logging.manager.get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # Start workflow
            self.sink.handle({
                "kind": "workflow_start", 
                "workflow_id": workflow_id,
                "workflow_name": "test_workflow"
            })
            
            # Add LLM activity
            self.sink.handle({
                "kind": "llm_response",
                "workflow_id": workflow_id,
                "agent_name": "Agent1",
                "tokens_prompt": 100,
                "tokens_completion": 50,
                "cost_estimate": 0.005
            })
            
            # End workflow
            self.sink.handle({
                "kind": "workflow_end", 
                "workflow_id": workflow_id
            })
            
            # Verify summary was emitted
            mock_logger.emit.assert_called_once()
            call_args = mock_logger.emit.call_args
            assert call_args[0][0] == "workflow_summary"
            
            # Verify summary content
            summary = call_args[1]  # kwargs
            assert summary["session_id"] == workflow_id
            assert summary["workflow_name"] == "test_workflow"
            assert summary["framework"] == "langgraph"
            assert summary["llm_calls"] == 1
            assert summary["tokens"]["total"] == 150
            assert summary["cost_estimate"] == 0.005
            assert "nodes" in summary  # LangGraph exposes nodes

    def test_emits_summary_on_collaboration_completion(self):
        """Test sink emits summary when collaboration completes"""
        session_id = "S1"
        
        with patch('core.tools.logging.manager.get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # Start collaboration
            self.sink.handle({
                "kind": "collaboration_start", 
                "session_id": session_id
            })
            
            # Add LLM activity
            self.sink.handle({
                "kind": "llm_response",
                "session_id": session_id,
                "agent_name": "Agent1",
                "tokens_prompt": 100,
                "tokens_completion": 50,
                "cost_estimate": 0.005
            })
            
            # Complete collaboration with final turn
            self.sink.handle({
                "kind": "collaboration_completion", 
                "session_id": session_id,
                "final_turn": 2
            })
            
            # Verify summary was emitted
            mock_logger.emit.assert_called_once()
            call_args = mock_logger.emit.call_args
            assert call_args[0][0] == "workflow_summary"
            
            # Verify summary content
            summary = call_args[1]  # kwargs
            assert summary["session_id"] == session_id
            assert summary["framework"] == "autogen"
            assert summary["llm_calls"] == 1
            assert summary["tokens"]["total"] == 150
            assert summary["cost_estimate"] == 0.005
            assert "turns" in summary  # Autogen exposes turns
            assert summary["turns"] == 2

    def test_cleans_up_after_summary(self):
        """Test sink cleans up session data after emitting summary"""
        session_id = "S1"
        
        with patch('core.tools.logging.manager.get_logger'):
            # Start and end collaboration
            self.sink.handle({
                "kind": "collaboration_start", 
                "session_id": session_id
            })
            self.sink.handle({
                "kind": "collaboration_completion", 
                "session_id": session_id
            })
            
            # Verify session was cleaned up
            assert session_id not in self.sink._runs

    def test_handles_errors(self):
        """Test sink tracks error events"""
        session_id = "S1"
        
        # Start collaboration
        self.sink.handle({
            "kind": "collaboration_start", 
            "session_id": session_id
        })
        
        # Add error
        self.sink.handle({
            "kind": "error",
            "session_id": session_id,
            "error": "Something went wrong"
        })
        
        run = self.sink._runs[session_id]
        assert "Something went wrong" in run.errors
        assert len(run.errors) == 1

    def test_handles_metadata(self):
        """Test sink tracks metadata"""
        session_id = "S1"
        
        # Start collaboration
        self.sink.handle({
            "kind": "collaboration_start", 
            "session_id": session_id
        })
        
        # Add metadata
        self.sink.handle({
            "kind": "agent_message",
            "session_id": session_id,
            "meta": {"priority": "high", "user_id": "123"}
        })
        
        run = self.sink._runs[session_id]
        assert run.meta["priority"] == "high"
        assert run.meta["user_id"] == "123"
