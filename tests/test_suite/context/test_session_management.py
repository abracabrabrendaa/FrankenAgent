#!/usr/bin/env python3
"""
Session Management Tests

Tests the SessionManager functionality including:
- Session lifecycle (create, clear, delete)
- Per-agent history tracking
- Shared history management
- Turn tracking and collaboration context
- Metadata management
"""

import pytest
import uuid
from core.session.session_manager import SessionManager


class TestSessionManager:
    """Test SessionManager functionality"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.sm = SessionManager()
        self.test_session_id = "test_session_123"
        self.agent1 = "coder_agent"
        self.agent2 = "designer_agent"
    
    def test_ensure_session_creates_new_session(self):
        """Test session creation"""
        # Test with None (should generate new ID)
        session_id = self.sm.ensure_session(None)
        assert session_id is not None
        assert isinstance(session_id, str)
        assert len(session_id) > 0
        
        # Test with existing ID
        session_id2 = self.sm.ensure_session(self.test_session_id)
        assert session_id2 == self.test_session_id
        
        # Verify session exists
        history = self.sm.get_shared_history(self.test_session_id)
        assert isinstance(history, list)
    
    def test_add_and_get_agent_history(self):
        """Test per-agent history tracking"""
        session_id = self.sm.ensure_session(self.test_session_id)
        
        # Add messages for agent1
        self.sm.add_agent_message(session_id, self.agent1, "Hello from coder")
        self.sm.add_agent_message(session_id, self.agent1, "I can help with coding")
        
        # Add messages for agent2
        self.sm.add_agent_message(session_id, self.agent2, "Hello from designer")
        
        # Get formatted history
        agent1_history = self.sm.get_agent_history(session_id, self.agent1)
        agent2_history = self.sm.get_agent_history(session_id, self.agent2)
        
        assert len(agent1_history) == 2
        assert len(agent2_history) == 1
        assert agent1_history[0] == f"{self.agent1}: Hello from coder"
        assert agent1_history[1] == f"{self.agent1}: I can help with coding"
        assert agent2_history[0] == f"{self.agent2}: Hello from designer"
    
    def test_add_and_get_shared_history(self):
        """Test shared history tracking"""
        session_id = self.sm.ensure_session(self.test_session_id)
        
        # Add shared messages
        self.sm.add_shared(session_id, "user", "Create a website", role="user")
        self.sm.add_shared(session_id, self.agent1, "I'll help with the backend", role="assistant")
        self.sm.add_shared(session_id, self.agent2, "I'll handle the frontend", role="assistant")
        
        # Get shared history
        shared_history = self.sm.get_shared_history(session_id)
        
        assert len(shared_history) == 3
        assert shared_history[0]["source"] == "user"
        assert shared_history[0]["content"] == "Create a website"
        assert shared_history[0]["role"] == "user"
        assert shared_history[1]["source"] == self.agent1
        assert shared_history[1]["content"] == "I'll help with the backend"
        assert shared_history[1]["role"] == "assistant"
    
    def test_turn_tracking(self):
        """Test per-agent turn tracking"""
        session_id = self.sm.ensure_session(self.test_session_id)
        
        # Initial turns should be 0
        assert self.sm.get_turn(session_id, self.agent1) == 0
        assert self.sm.get_turn(session_id, self.agent2) == 0
        
        # Increment turns
        turn1 = self.sm.increment_turn(session_id, self.agent1)
        turn2 = self.sm.increment_turn(session_id, self.agent1)
        turn3 = self.sm.increment_turn(session_id, self.agent2)
        
        assert turn1 == 1
        assert turn2 == 2
        assert turn3 == 1
        
        # Verify current turns
        assert self.sm.get_turn(session_id, self.agent1) == 2
        assert self.sm.get_turn(session_id, self.agent2) == 1
    
    def test_total_turns(self):
        """Test total turn counting"""
        session_id = self.sm.ensure_session(self.test_session_id)
        
        # Initially 0
        assert self.sm.get_total_turns(session_id) == 0
        
        # Add some shared messages
        self.sm.add_shared(session_id, "user", "Message 1")
        self.sm.add_shared(session_id, self.agent1, "Message 2")
        self.sm.add_shared(session_id, self.agent2, "Message 3")
        
        # Should be 3 total
        assert self.sm.get_total_turns(session_id) == 3
    
    def test_collaboration_context(self):
        """Test collaboration context management"""
        session_id = self.sm.ensure_session(self.test_session_id)
        
        # Initially empty
        context = self.sm.get_collaboration_context(session_id)
        assert context == {}
        
        # Update context
        test_context = {
            "goal": "Create a website",
            "user_request": "Build a portfolio site",
            "workflow_context": {"framework": "React"}
        }
        self.sm.update_collaboration_context(session_id, test_context)
        
        # Get updated context
        context = self.sm.get_collaboration_context(session_id)
        assert context["goal"] == "Create a website"
        assert context["user_request"] == "Build a portfolio site"
        assert context["workflow_context"]["framework"] == "React"
        
        # Update with additional context
        additional_context = {"priority": "high"}
        self.sm.update_collaboration_context(session_id, additional_context)
        
        # Should merge contexts
        context = self.sm.get_collaboration_context(session_id)
        assert context["goal"] == "Create a website"  # Original preserved
        assert context["priority"] == "high"  # New added
    
    def test_extract_collaboration_context(self):
        """Test context extraction from workflow state"""
        # Create test workflow state
        workflow_state = {
            "goal": "Build a web app",
            "workflow_context": {"tech_stack": "React + Node"},
            "user_request": "Create a todo app",
            "iteration_count": 2,
            "other_field": "should_be_ignored"
        }
        
        # Extract context
        context = self.sm.extract_collaboration_context(workflow_state)
        
        # Should only include expected fields
        assert context["goal"] == "Build a web app"
        assert context["workflow_context"]["tech_stack"] == "React + Node"
        assert context["user_request"] == "Create a todo app"
        assert context["iteration_count"] == 2
        assert "other_field" not in context
    
    def test_meta_management(self):
        """Test metadata management"""
        session_id = self.sm.ensure_session(self.test_session_id)
        
        # Initially empty
        meta = self.sm.get_meta(session_id)
        assert meta == {}
        
        # Update meta
        test_meta = {
            "pattern_type": "round_robin",
            "agents": ["coder", "designer"],
            "max_turns": 10,
            "status": "running"
        }
        self.sm.update_meta(session_id, test_meta)
        
        # Get meta
        meta = self.sm.get_meta(session_id)
        assert meta["pattern_type"] == "round_robin"
        assert meta["agents"] == ["coder", "designer"]
        assert meta["max_turns"] == 10
        assert meta["status"] == "running"
        
        # Update with additional meta
        additional_meta = {"current_index": 1}
        self.sm.update_meta(session_id, additional_meta)
        
        # Should merge meta
        meta = self.sm.get_meta(session_id)
        assert meta["pattern_type"] == "round_robin"  # Original preserved
        assert meta["current_index"] == 1  # New added
    
    def test_session_clearing(self):
        """Test session clearing and deletion"""
        session_id = self.sm.ensure_session(self.test_session_id)
        
        # Add some data
        self.sm.add_agent_message(session_id, self.agent1, "Test message")
        self.sm.add_shared(session_id, "user", "Test shared")
        self.sm.update_collaboration_context(session_id, {"test": "data"})
        self.sm.update_meta(session_id, {"test_meta": "value"})
        self.sm.increment_turn(session_id, self.agent1)
        
        # Verify data exists
        assert len(self.sm.get_agent_history(session_id, self.agent1)) == 1
        assert len(self.sm.get_shared_history(session_id)) == 1
        assert self.sm.get_collaboration_context(session_id)["test"] == "data"
        assert self.sm.get_meta(session_id)["test_meta"] == "value"
        assert self.sm.get_turn(session_id, self.agent1) == 1
        
        # Clear session
        self.sm.clear(session_id)
        
        # Verify data is cleared
        assert len(self.sm.get_agent_history(session_id, self.agent1)) == 0
        assert len(self.sm.get_shared_history(session_id)) == 0
        assert self.sm.get_collaboration_context(session_id) == {}
        assert self.sm.get_meta(session_id) == {}
        assert self.sm.get_turn(session_id, self.agent1) == 0
        
        # Delete session
        self.sm.delete(session_id)
        
        # Session should be gone
        assert session_id not in self.sm._sessions
    
    def test_get_history_complete(self):
        """Test getting complete session history"""
        session_id = self.sm.ensure_session(self.test_session_id)
        
        # Add various data
        self.sm.add_agent_message(session_id, self.agent1, "Agent 1 message")
        self.sm.add_agent_message(session_id, self.agent2, "Agent 2 message")
        self.sm.add_shared(session_id, "user", "Shared message")
        self.sm.update_collaboration_context(session_id, {"goal": "test"})
        self.sm.update_meta(session_id, {"status": "running"})
        self.sm.increment_turn(session_id, self.agent1)
        
        # Get complete history
        history = self.sm.get_history(session_id)
        
        # Verify structure
        assert "shared" in history
        assert "per_agent" in history
        assert "turns" in history
        assert "meta" in history
        assert "collaboration_context" in history
        
        # Verify data
        assert len(history["shared"]) == 1
        assert len(history["per_agent"][self.agent1]) == 1
        assert len(history["per_agent"][self.agent2]) == 1
        assert history["turns"][self.agent1] == 1
        assert history["meta"]["status"] == "running"
        assert history["collaboration_context"]["goal"] == "test"
    
    def test_multiple_sessions(self):
        """Test multiple sessions don't interfere"""
        session1 = self.sm.ensure_session("session_1")
        session2 = self.sm.ensure_session("session_2")
        
        # Add data to session1
        self.sm.add_agent_message(session1, self.agent1, "Session 1 message")
        self.sm.add_shared(session1, "user", "Session 1 shared")
        self.sm.update_collaboration_context(session1, {"session": "1"})
        
        # Add data to session2
        self.sm.add_agent_message(session2, self.agent1, "Session 2 message")
        self.sm.add_shared(session2, "user", "Session 2 shared")
        self.sm.update_collaboration_context(session2, {"session": "2"})
        
        # Verify sessions are isolated
        assert len(self.sm.get_agent_history(session1, self.agent1)) == 1
        assert len(self.sm.get_agent_history(session2, self.agent1)) == 1
        assert self.sm.get_agent_history(session1, self.agent1)[0] == f"{self.agent1}: Session 1 message"
        assert self.sm.get_agent_history(session2, self.agent1)[0] == f"{self.agent1}: Session 2 message"
        
        assert self.sm.get_collaboration_context(session1)["session"] == "1"
        assert self.sm.get_collaboration_context(session2)["session"] == "2"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
