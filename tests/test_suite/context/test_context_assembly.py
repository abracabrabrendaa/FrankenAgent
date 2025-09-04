#!/usr/bin/env python3
"""
Context Assembly Tests

Tests the ContextAssembler functionality including:
- Basic context assembly from multiple sources
- Turn number increment handling
- Override application
- History inclusion/exclusion
- Services injection
"""

import pytest
from core.agents.core.services.context_assembler import assemble_ctx
from core.session.session_manager import SessionManager


class DummyAgent:
    """Mock agent for testing context assembly"""
    def __init__(self, name: str = "agent", role: str = "assistant", goal: str = "Do helpful work", backstory: str = "", state=None):
        self.name = name
        self.role = role
        self.goal = goal
        self.backstory = backstory
        self.state = state or {}


class TestContextAssembler:
    """Test ContextAssembler functionality"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.sessions = SessionManager()
        self.session_id = self.sessions.ensure_session("ctx_session")
        self.agent = DummyAgent(
            name="coder", 
            role="developer", 
            goal="Write clean code", 
            backstory="Calm and precise",
            state={"current_task": "API development"}
        )

        # Seed collaboration context and history
        self.sessions.update_collaboration_context(self.session_id, {
            "user_request": "Build a REST API",
            "workflow_context": {"framework": "FastAPI", "db": "PostgreSQL"},
            "iteration_count": 2
        })
        self.sessions.add_shared(self.session_id, "user", "Please create a REST API")
        self.sessions.add_agent_message(self.session_id, "coder", "Sure, I'll use FastAPI")

    def test_basic_ctx_assembly(self):
        """Test basic context assembly from multiple sources"""
        ctx = assemble_ctx(
            session_id=self.session_id,
            agent=self.agent,
            sessions=self.sessions,
            mode="chat",
            input_payload={"content": "Initial planning"}
        )

        # Verify user_text from collaboration context
        assert ctx["user_text"] == "Build a REST API"
        
        # Verify input payload
        assert ctx["input"]["content"] == "Initial planning"
        
        # Verify agent metadata
        assert ctx["meta"]["goal"] == "Write clean code"
        assert ctx["meta"]["role"] == "developer"
        assert ctx["meta"]["backstory"] == "Calm and precise"
        assert ctx["meta"]["session_id"] == self.session_id
        
        # Verify session data
        assert isinstance(ctx["meta"].get("history"), list)
        assert ctx["meta"]["workflow_context"]["framework"] == "FastAPI"
        assert ctx["meta"]["iteration_count"] == 2
        
        # Verify agent state
        assert ctx["state"]["current_task"] == "API development"

    def test_turn_number_increment(self):
        """Test turn number increment handling"""
        # No turns yet, assemble should show next turn as 1
        ctx1 = assemble_ctx(
            session_id=self.session_id,
            agent=self.agent,
            sessions=self.sessions
        )
        assert ctx1["meta"]["turn_number"] == 1

        # After increment, next turn should reflect +1
        self.sessions.increment_turn(self.session_id, self.agent.name)
        ctx2 = assemble_ctx(
            session_id=self.session_id,
            agent=self.agent,
            sessions=self.sessions
        )
        assert ctx2["meta"]["turn_number"] == 2

    def test_overrides(self):
        """Test override application to assembled context"""
        ctx = assemble_ctx(
            session_id=self.session_id,
            agent=self.agent,
            sessions=self.sessions,
            overrides={
                "user_text": "Override task",
                "input": {"extra": True, "priority": "high"},
                "meta": {"mode": "workflow", "custom_field": "value"},
                "state": {"step": 1, "override_state": True}
            }
        )

        # Verify overrides are applied
        assert ctx["user_text"] == "Override task"
        assert ctx["input"]["extra"] is True
        assert ctx["input"]["priority"] == "high"
        assert ctx["meta"]["mode"] == "workflow"
        assert ctx["meta"]["custom_field"] == "value"
        assert ctx["state"]["step"] == 1
        assert ctx["state"]["override_state"] is True
        
        # Verify original values are preserved where not overridden
        assert ctx["meta"]["goal"] == "Write clean code"
        assert ctx["state"]["current_task"] == "API development"

    def test_exclude_history(self):
        """Test history inclusion/exclusion"""
        # With history (default)
        ctx_with_history = assemble_ctx(
            session_id=self.session_id,
            agent=self.agent,
            sessions=self.sessions
        )
        assert "history" in ctx_with_history["meta"]
        assert len(ctx_with_history["meta"]["history"]) > 0

        # Without history
        ctx_without_history = assemble_ctx(
            session_id=self.session_id,
            agent=self.agent,
            sessions=self.sessions,
            include_history=False
        )
        assert "history" not in ctx_without_history["meta"]

    def test_services_injection(self):
        """Test services injection into context"""
        mock_services = {
            "memory": "mock_memory_service",
            "prompt": "mock_prompt_service",
            "inference": "mock_inference_service"
        }
        
        ctx = assemble_ctx(
            session_id=self.session_id,
            agent=self.agent,
            sessions=self.sessions,
            services=mock_services
        )
        
        # Verify services are injected
        assert "svc" in ctx
        assert ctx["svc"]["memory"] == "mock_memory_service"
        assert ctx["svc"]["prompt"] == "mock_prompt_service"
        assert ctx["svc"]["inference"] == "mock_inference_service"
        
        # Verify agent metadata is added to services
        assert "agent_meta" in ctx["svc"]
        assert ctx["svc"]["agent_meta"]["name"] == "coder"
        assert ctx["svc"]["agent_meta"]["role"] == "developer"
        assert ctx["svc"]["agent_meta"]["goal"] == "Write clean code"

    def test_stream_mode(self):
        """Test stream mode context assembly"""
        ctx = assemble_ctx(
            session_id=self.session_id,
            agent=self.agent,
            sessions=self.sessions,
            mode="stream"
        )
        
        # Verify streaming flag is set
        assert ctx["meta"]["streaming"] is True
        assert ctx["meta"]["mode"] == "stream"

    def test_empty_input_payload(self):
        """Test context assembly with empty input payload"""
        ctx = assemble_ctx(
            session_id=self.session_id,
            agent=self.agent,
            sessions=self.sessions
        )
        
        # Should have empty input dict
        assert ctx["input"] == {}

    def test_none_overrides(self):
        """Test context assembly with None overrides"""
        ctx = assemble_ctx(
            session_id=self.session_id,
            agent=self.agent,
            sessions=self.sessions,
            overrides=None
        )
        
        # Should work without errors
        assert ctx["user_text"] == "Build a REST API"
        assert ctx["meta"]["goal"] == "Write clean code"

    def test_agent_without_optional_attributes(self):
        """Test context assembly with agent missing optional attributes"""
        minimal_agent = DummyAgent(name="minimal")
        
        ctx = assemble_ctx(
            session_id=self.session_id,
            agent=minimal_agent,
            sessions=self.sessions
        )
        
        # Should handle missing attributes gracefully
        assert ctx["meta"]["role"] is None
        assert ctx["meta"]["goal"] == "Do helpful work"  # Default value
        assert ctx["meta"]["backstory"] is None
        assert ctx["state"] == {}

    def test_context_structure_consistency(self):
        """Test that assembled context has consistent structure"""
        ctx = assemble_ctx(
            session_id=self.session_id,
            agent=self.agent,
            sessions=self.sessions
        )
        
        # Verify required top-level keys
        required_keys = ["input", "user_text", "meta", "state"]
        for key in required_keys:
            assert key in ctx
        
        # Verify meta sub-structure
        meta_keys = ["mode", "role", "goal", "backstory", "session_id", "turn_number", "workflow_context", "iteration_count"]
        for key in meta_keys:
            assert key in ctx["meta"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
