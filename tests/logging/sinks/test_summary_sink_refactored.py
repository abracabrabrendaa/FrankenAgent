"""
Tests for the refactored table-driven SummarySink

Covers LangGraph, AutoGen, interleaved sessions, and stale flush scenarios.
"""

import pytest
import time
from unittest.mock import Mock, patch
from core.tools.logging.sinks.summary_sink import SummarySink


class TestSummarySinkRefactored:
    """Test the refactored table-driven SummarySink"""

    def setup_method(self):
        """Set up a fresh SummarySink for each test"""
        self.sink = SummarySink(stale_timeout_sec=1)  # Short timeout for testing

    def test_reducer_mapping(self):
        """Test that all event kinds map to appropriate reducers"""
        assert "workflow_start" in self.sink._reducers
        assert "collaboration_start" in self.sink._reducers
        assert "agent_start" in self.sink._reducers
        assert "llm_response" in self.sink._reducers
        assert "error" in self.sink._reducers

    def test_langgraph_path(self):
        """Test complete LangGraph workflow path"""
        with patch('core.tools.logging.core.manager.get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # LangGraph workflow
            self.sink.handle({
                "kind": "workflow_start",
                "workflow_id": "langgraph_001",
                "framework": "langgraph",
                "workflow_name": "test_workflow"
            })
            
            self.sink.handle({
                "kind": "llm_response",
                "workflow_id": "langgraph_001",
                "agent_name": "test_agent",
                "tokens_prompt": 100,
                "tokens_completion": 50,
                "cost_estimate": 0.002
            })
            
            self.sink.handle({
                "kind": "workflow_end",
                "workflow_id": "langgraph_001",
                "success": True
            })
            
            # Verify summary was emitted
            mock_logger.emit.assert_called_once()
            call_args = mock_logger.emit.call_args[1]
            assert call_args["session_id"] == "langgraph_001"
            assert call_args["framework"] == "langgraph"
            assert call_args["llm_calls"] == 1
            assert call_args["tokens"]["total"] == 150
            assert call_args["cost_estimate"] == 0.002

    def test_autogen_path(self):
        """Test complete AutoGen collaboration path"""
        with patch('core.tools.logging.core.manager.get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # AutoGen collaboration
            self.sink.handle({
                "kind": "collaboration_start",
                "session_id": "autogen_001",
                "framework": "autogen",
                "pattern_type": "round_robin"
            })
            
            self.sink.handle({
                "kind": "agent_selected",
                "session_id": "autogen_001",
                "agent_name": "agent_1",
                "turn": 1
            })
            
            self.sink.handle({
                "kind": "agent_result",
                "session_id": "autogen_001",
                "agent_name": "agent_1",
                "result_preview": "Test result"
            })
            
            self.sink.handle({
                "kind": "llm_response",
                "session_id": "autogen_001",
                "agent_name": "agent_1",
                "tokens_prompt": 200,
                "tokens_completion": 100,
                "cost_estimate": 0.004
            })
            
            self.sink.handle({
                "kind": "collaboration_completion",
                "session_id": "autogen_001",
                "final_turn": 1
            })
            
            # Verify summary was emitted
            mock_logger.emit.assert_called_once()
            call_args = mock_logger.emit.call_args[1]
            assert call_args["session_id"] == "autogen_001"
            assert call_args["framework"] == "autogen"
            assert call_args["agents"] == ["agent_1"]
            assert call_args["turns"] == 1
            assert call_args["agent_results"] == 1
            assert call_args["llm_calls"] == 1
            assert call_args["tokens"]["total"] == 300
            assert call_args["cost_estimate"] == 0.004

    def test_interleaved_sessions(self):
        """Test interleaved events for two different sessions"""
        with patch('core.tools.logging.core.manager.get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # Interleaved events for two sessions
            events = [
                {"kind": "workflow_start", "workflow_id": "session_a", "framework": "langgraph"},
                {"kind": "collaboration_start", "session_id": "session_b", "framework": "autogen"},
                {"kind": "llm_response", "workflow_id": "session_a", "agent_name": "agent_a", "tokens_prompt": 50, "tokens_completion": 25, "cost_estimate": 0.001},
                {"kind": "agent_selected", "session_id": "session_b", "agent_name": "agent_b", "turn": 1},
                {"kind": "workflow_end", "workflow_id": "session_a", "success": True},
                {"kind": "collaboration_completion", "session_id": "session_b", "final_turn": 1}
            ]
            
            for event in events:
                self.sink.handle(event)
            
            # Verify two summaries were emitted
            assert mock_logger.emit.call_count == 2
            
            # Check session_a summary
            session_a_call = mock_logger.emit.call_args_list[0][1]
            assert session_a_call["session_id"] == "session_a"
            assert session_a_call["framework"] == "langgraph"
            assert session_a_call["llm_calls"] == 1
            
            # Check session_b summary
            session_b_call = mock_logger.emit.call_args_list[1][1]
            assert session_b_call["session_id"] == "session_b"
            assert session_b_call["framework"] == "autogen"
            assert session_b_call["turns"] == 1

    def test_stale_flush(self):
        """Test that stale sessions are flushed after timeout"""
        with patch('core.tools.logging.core.manager.get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # Start a session but don't end it
            self.sink.handle({
                "kind": "workflow_start",
                "workflow_id": "stale_session",
                "framework": "langgraph"
            })
            
            # Add some activity
            self.sink.handle({
                "kind": "llm_response",
                "workflow_id": "stale_session",
                "agent_name": "test_agent",
                "tokens_prompt": 100,
                "tokens_completion": 50,
                "cost_estimate": 0.002
            })
            
            # Wait for stale timeout (1 second in test config)
            time.sleep(1.1)
            
            # Force stale check using the public method
            flushed_count = self.sink.force_stale_check()
            assert flushed_count == 1, f"Expected 1 stale session to be flushed, got {flushed_count}"
            
            # Verify stale session was flushed
            mock_logger.emit.assert_called_once()
            call_args = mock_logger.emit.call_args[1]
            assert call_args["session_id"] == "stale_session"
            assert call_args["llm_calls"] == 1
            assert call_args["tokens"]["total"] == 150

    def test_ignore_non_contributing_events(self):
        """Test that non-summary events are ignored"""
        with patch('core.tools.logging.core.manager.get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # Non-contributing events
            self.sink.handle({"kind": "debug", "message": "debug info"})
            self.sink.handle({"kind": "info", "message": "info message"})
            
            # Verify no summaries were emitted
            mock_logger.emit.assert_not_called()

    def test_missing_session_id_ignored(self):
        """Test that events without session_id are ignored"""
        with patch('core.tools.logging.core.manager.get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            # Events without session identification
            self.sink.handle({"kind": "workflow_start", "workflow_name": "test"})
            self.sink.handle({"kind": "llm_response", "agent_name": "test", "tokens_prompt": 100})
            
            # Verify no summaries were emitted
            mock_logger.emit.assert_not_called()

    def test_backward_compatibility_methods(self):
        """Test backward compatibility methods still work"""
        # Start a session
        self.sink.handle({
            "kind": "workflow_start",
            "workflow_id": "compat_test",
            "workflow_name": "test_workflow"
        })
        
        # Test get_workflow_summary
        summary = self.sink.get_workflow_summary("test_workflow")
        assert summary["session_id"] == "compat_test"
        
        # Test get_all_summaries (should be empty since session not ended)
        all_summaries = self.sink.get_all_summaries()
        assert len(all_summaries) == 0

    def test_by_agent_map_consistency(self):
        """Test that by_agent map is consistent with agents array"""
        sink = SummarySink()
        
        # Simulate a LangGraph workflow with multiple agents
        events = [
            {"kind": "workflow_start", "workflow_id": "test-123", "ts": 1000},
            {"kind": "llm_response", "workflow_id": "test-123", "agent_name": "agent1", "model": "gpt-4", "tokens_prompt": 100, "tokens_completion": 50, "cost_estimate": 0.01, "ts": 1100},
            {"kind": "llm_response", "workflow_id": "test-123", "agent_name": "agent2", "model": "gpt-3.5", "tokens_prompt": 80, "tokens_completion": 40, "cost_estimate": 0.005, "ts": 1200},
            {"kind": "workflow_end", "workflow_id": "test-123", "ts": 1300}
        ]
        
        for event in events:
            sink.handle(event)
        
        # Verify both structures exist and are consistent
        self.assertIn("agents", sink._runs["test-123"].finish())
        self.assertIn("summary", sink._runs["test-123"].finish())
        self.assertIn("token_usage", sink._runs["test-123"].finish()["summary"])
        self.assertIn("by_agent", sink._runs["test-123"].finish()["summary"]["token_usage"])
        
        # Verify consistency: sum of by_agent tokens equals total tokens
        by_agent = sink._runs["test-123"].finish()["summary"]["token_usage"]["by_agent"]
        total_tokens = sink._runs["test-123"].finish()["summary"]["token_usage"]["total_tokens"]
        
        sum_by_agent = sum(by_agent[name]["tokens"] for name in by_agent)
        self.assertEqual(sum_by_agent, total_tokens)
        
        # Verify agent1 details
        self.assertEqual(by_agent["agent1"]["tokens"], 150)
        self.assertEqual(by_agent["agent1"]["cost"], 0.01)
        self.assertEqual(by_agent["agent1"]["runs"], 1)
        self.assertEqual(by_agent["agent1"]["model"], "gpt-4")

    def test_identifier_presence_langgraph(self):
        """Test that workflow_id is present for LangGraph runs"""
        sink = SummarySink()
        
        events = [
            {"kind": "workflow_start", "workflow_id": "test-456", "ts": 1000},
            {"kind": "llm_response", "workflow_id": "test-456", "agent_name": "agent1", "model": "gpt-4", "tokens_prompt": 100, "tokens_completion": 50, "ts": 1100},
            {"kind": "workflow_end", "workflow_id": "test-456", "ts": 1200}
        ]
        
        for event in events:
            sink.handle(event)
        
        # Verify workflow_id is present in final payload
        payload = sink._runs["test-456"].finish()
        self.assertIn("workflow_id", payload)
        self.assertEqual(payload["workflow_id"], "test-456")

    def test_node_exposure_langgraph(self):
        """Test that node count is exposed for LangGraph runs"""
        sink = SummarySink()
        
        events = [
            {"kind": "workflow_start", "workflow_id": "test-789", "ts": 1000},
            {"kind": "node_start", "workflow_id": "test-789", "node_name": "node1", "ts": 1100},
            {"kind": "node_end", "workflow_id": "test-789", "node_name": "node1", "ts": 1200},
            {"kind": "node_start", "workflow_id": "test-789", "node_name": "node2", "ts": 1300},
            {"kind": "node_end", "workflow_id": "test-789", "node_name": "node2", "ts": 1400},
            {"kind": "workflow_end", "workflow_id": "test-789", "ts": 1500}
        ]
        
        for event in events:
            sink.handle(event)
        
        # Verify nodes count is exposed
        payload = sink._runs["test-789"].finish()
        self.assertIn("nodes", payload)
        self.assertEqual(payload["nodes"], 2)

    def test_session_id_fallback(self):
        """Test that session_id is always present as fallback"""
        sink = SummarySink()
        
        events = [
            {"kind": "workflow_start", "workflow_id": "test-fallback", "ts": 1000},
            {"kind": "workflow_end", "workflow_id": "test-fallback", "ts": 1100}
        ]
        
        for event in events:
            sink.handle(event)
        
        # Verify session_id is present even without LLM calls
        payload = sink._runs["test-fallback"].finish()
        self.assertIn("session_id", payload)
        self.assertEqual(payload["session_id"], "test-fallback")

    def test_langgraph_run_id_session_binding(self):
        """Test that LangGraph llm_response events with run_id bind to the correct workflow session"""
        sink = SummarySink()
        
        # Simulate LangGraph workflow with run_id
        events = [
            {"kind": "workflow_start", "workflow_id": "WF1", "run_id": "RID1", "workflow_name": "test", "ts": 1000},
            {"kind": "llm_response", "run_id": "RID1", "agent_name": "agent1", "model": "gpt-4", "tokens_prompt": 100, "tokens_completion": 50, "ts": 1100},
            {"kind": "llm_response", "run_id": "RID1", "agent_name": "agent2", "model": "gpt-3.5", "tokens_prompt": 80, "tokens_completion": 40, "ts": 1200},
            {"kind": "workflow_end", "workflow_id": "WF1", "ts": 1300}
        ]
        
        for event in events:
            sink.handle(event)
        
        # Verify the workflow session has the LLM data
        workflow_session = sink._runs.get("WF1")
        self.assertIsNotNone(workflow_session, "Workflow session should exist")
        self.assertEqual(workflow_session.totals["llm_calls"], 2)
        self.assertEqual(workflow_session.totals["tokens_prompt"], 180)
        self.assertEqual(workflow_session.totals["tokens_completion"], 90)
        
        # Verify no orphaned run_id session exists
        run_session = sink._runs.get("RID1")
        self.assertIsNone(run_session, "Run ID session should not exist separately")
        
        # Verify run_id mapping was cleaned up
        self.assertEqual(len(sink._run_to_session), 0, "Run ID mapping should be cleaned up")

    def test_autogen_session_id_unchanged(self):
        """Test that Autogen workflows still work with session_id"""
        sink = SummarySink()
        
        # Simulate Autogen workflow with session_id
        events = [
            {"kind": "collaboration_start", "session_id": "SESS1", "workflow_name": "test", "ts": 1000},
            {"kind": "llm_response", "session_id": "SESS1", "agent_name": "agent1", "model": "gpt-4", "tokens_prompt": 100, "tokens_completion": 50, "ts": 1100},
            {"kind": "collaboration_completion", "session_id": "SESS1", "ts": 1200}
        ]
        
        for event in events:
            sink.handle(event)
        
        # Verify the session has the LLM data
        session = sink._runs.get("SESS1")
        self.assertIsNotNone(session, "Session should exist")
        self.assertEqual(session.totals["llm_calls"], 1)
        self.assertEqual(session.totals["tokens_prompt"], 100)
        self.assertEqual(session.totals["tokens_completion"], 50)
