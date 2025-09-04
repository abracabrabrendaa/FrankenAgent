#!/usr/bin/env python3
"""
Workflow Integration Tests

Tests the integration of context management with real workflow scenarios:
- Session management in workflow execution
- Context assembly during agent interactions
- Multi-turn conversation simulation
- Collaboration context persistence
"""

import pytest
import asyncio
from core.session.session_manager import SessionManager
from core.agents.core.services.context_assembler import assemble_ctx
from core.frameworks.autogen.collaboration.base.enhanced_collaboration_manager import EnhancedCollaborationManager


class MockAgent:
    """Mock agent for testing workflow integration"""
    def __init__(self, name: str, role: str, goal: str, backstory: str = ""):
        self.name = name
        self.role = role
        self.goal = goal
        self.backstory = backstory
        self.state = {}
    
    async def process(self, ctx: dict) -> dict:
        """Mock agent processing"""
        # Simulate agent thinking and response
        turn_number = ctx.get("meta", {}).get("turn_number", 1)
        user_text = ctx.get("user_text", "")
        
        if "coder" in self.name.lower():
            response = f"Turn {turn_number}: I'll handle the backend development for '{user_text}'"
        elif "designer" in self.name.lower():
            response = f"Turn {turn_number}: I'll create the frontend design for '{user_text}'"
        elif "tester" in self.name.lower():
            response = f"Turn {turn_number}: I'll write tests for the '{user_text}' project"
        else:
            response = f"Turn {turn_number}: Processing request '{user_text}'"
        
        return {
            "reply": response,
            "artifacts": {"turn": turn_number, "role": self.role},
            "metadata": {"action": f"{self.role}_response"}
        }


class TestWorkflowIntegration:
    """Test workflow integration with context management"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.session_manager = SessionManager()
        self.session_id = self.session_manager.ensure_session("workflow_integration_test")
        
        # Create mock agents
        self.coder = MockAgent("CoderAgent", "developer", "Write clean, efficient code")
        self.designer = MockAgent("DesignerAgent", "designer", "Create beautiful user interfaces")
        self.tester = MockAgent("TesterAgent", "tester", "Ensure code quality and reliability")
        
        # Set up collaboration context
        self.workflow_state = {
            "goal": "Create a modern web application",
            "user_request": "Build a todo list app with React frontend and Node.js backend",
            "workflow_context": {"framework": "React", "backend": "Node.js", "database": "MongoDB"},
            "iteration_count": 1
        }
        
        self.session_manager.update_collaboration_context(self.session_id, self.workflow_state)
        
        # Set up collaboration metadata
        self.collab_config = {
            "session_id": self.session_id,
            "agents": ["coder", "designer", "tester"],
            "pattern_type": "round_robin",
            "max_turns": 6,
            "status": "running"
        }
        self.session_manager.update_meta(self.session_id, self.collab_config)

    @pytest.mark.asyncio
    async def test_workflow_session_setup(self):
        """Test that workflow session is properly set up"""
        # Verify session exists
        assert self.session_id in self.session_manager._sessions
        
        # Verify collaboration context
        context = self.session_manager.get_collaboration_context(self.session_id)
        assert context["goal"] == "Create a modern web application"
        assert context["user_request"] == "Build a todo list app with React frontend and Node.js backend"
        assert context["workflow_context"]["framework"] == "React"
        
        # Verify metadata
        meta = self.session_manager.get_meta(self.session_id)
        assert meta["pattern_type"] == "round_robin"
        assert meta["agents"] == ["coder", "designer", "tester"]
        assert meta["max_turns"] == 6

    @pytest.mark.asyncio
    async def test_multi_turn_conversation_simulation(self):
        """Test multi-turn conversation simulation with context assembly"""
        print(f"\n🔄 Simulating 6-turn conversation...")
        
        # Simulate 6 turns of conversation
        for turn in range(1, 7):
            print(f"\n--- TURN {turn}/6 ---")
            
            # Determine which agent speaks this turn
            agent_index = (turn - 1) % 3
            agents = [self.coder, self.designer, self.tester]
            current_agent = agents[agent_index]
            
            # Assemble context for this agent
            ctx = assemble_ctx(
                session_id=self.session_id,
                agent=current_agent,
                sessions=self.session_manager,
                mode="workflow",
                input_payload={"content": f"Processing turn {turn}"},
                include_history=True
            )
            
            # Verify context assembly
            assert ctx["user_text"] == "Build a todo list app with React frontend and Node.js backend"
            assert ctx["meta"]["turn_number"] == turn
            assert ctx["meta"]["goal"] == current_agent.goal
            assert ctx["meta"]["role"] == current_agent.role
            assert ctx["meta"]["session_id"] == self.session_id
            
            # Process agent response
            result = await current_agent.process(ctx)
            response = result["reply"]
            
            print(f"🤖 {current_agent.name}: {response}")
            
            # Record agent response
            self.session_manager.add_agent_message(self.session_id, current_agent.name, response)
            self.session_manager.add_shared(self.session_id, current_agent.name, response)
            self.session_manager.increment_turn(self.session_id, current_agent.name)
            
            # Verify turn tracking
            assert self.session_manager.get_turn(self.session_id, current_agent.name) == turn

    @pytest.mark.asyncio
    async def test_context_persistence_across_turns(self):
        """Test that context persists correctly across conversation turns"""
        # Add some initial context
        initial_context = {"priority": "high", "deadline": "end_of_week"}
        self.session_manager.update_collaboration_context(self.session_id, initial_context)
        
        # Simulate a few turns
        for turn in range(1, 4):
            ctx = assemble_ctx(
                session_id=self.session_id,
                agent=self.coder,
                sessions=self.session_manager,
                mode="workflow"
            )
            
            # Verify context persistence
            assert ctx["meta"]["workflow_context"]["framework"] == "React"
            assert ctx["meta"]["workflow_context"]["backend"] == "Node.js"
            assert ctx["meta"]["workflow_context"]["database"] == "MongoDB"
            
            # Verify additional context
            collab_context = self.session_manager.get_collaboration_context(self.session_id)
            assert collab_context["priority"] == "high"
            assert collab_context["deadline"] == "end_of_week"
            
            # Simulate agent response
            result = await self.coder.process(ctx)
            self.session_manager.add_agent_message(self.session_id, self.coder.name, result["reply"])
            self.session_manager.add_shared(self.session_id, self.coder.name, result["reply"])
            self.session_manager.increment_turn(self.session_id, self.coder.name)

    @pytest.mark.asyncio
    async def test_collaboration_manager_integration(self):
        """Test integration with EnhancedCollaborationManager"""
        # Create collaboration manager
        mock_state = {"_collaboration": {}, "_display": None}
        collab_manager = EnhancedCollaborationManager(mock_state, sessions=self.session_manager)
        
        # Verify session manager is accessible
        assert collab_manager.sessions is self.session_manager
        
        # Verify session data is accessible through collaboration manager
        session_info = {
            "pattern_type": self.session_manager.get_meta(self.session_id).get("pattern_type"),
            "agents": self.session_manager.get_meta(self.session_id).get("agents"),
            "status": self.session_manager.get_meta(self.session_id).get("status")
        }
        
        assert session_info["pattern_type"] == "round_robin"
        assert session_info["agents"] == ["coder", "designer", "tester"]
        assert session_info["status"] == "running"

    @pytest.mark.asyncio
    async def test_history_accumulation(self):
        """Test that conversation history accumulates correctly"""
        # Simulate conversation
        conversation_parts = [
            ("user", "I need a todo app"),
            ("coder", "I'll build the backend with Node.js"),
            ("designer", "I'll create a React frontend"),
            ("tester", "I'll write comprehensive tests")
        ]
        
        for speaker, message in conversation_parts:
            self.session_manager.add_shared(self.session_id, speaker, message)
        
        # Verify shared history
        shared_history = self.session_manager.get_shared_history(self.session_id)
        assert len(shared_history) == 4
        
        # Verify agent-specific history
        coder_history = self.session_manager.get_agent_history(self.session_id, "coder")
        assert len(coder_history) == 1
        assert "coder: I'll build the backend with Node.js" in coder_history[0]
        
        # Verify complete history structure
        complete_history = self.session_manager.get_history(self.session_id)
        assert "shared" in complete_history
        assert "per_agent" in complete_history
        assert "turns" in complete_history
        assert "meta" in complete_history
        assert "collaboration_context" in complete_history

    @pytest.mark.asyncio
    async def test_session_cleanup_and_recovery(self):
        """Test session cleanup and recovery functionality"""
        # Add some data
        self.session_manager.add_agent_message(self.session_id, "coder", "Test message")
        self.session_manager.add_shared(self.session_id, "user", "Test shared")
        self.session_manager.update_collaboration_context(self.session_id, {"test": "data"})
        
        # Verify data exists
        assert len(self.session_manager.get_agent_history(self.session_id, "coder")) == 1
        assert len(self.session_manager.get_shared_history(self.session_id)) == 1
        
        # Clear session
        self.session_manager.clear(self.session_id)
        
        # Verify data is cleared
        assert len(self.session_manager.get_agent_history(self.session_id, "coder")) == 0
        assert len(self.session_manager.get_shared_history(self.session_id)) == 0
        
        # Verify context is preserved (should not be cleared by default)
        context = self.session_manager.get_collaboration_context(self.session_id)
        assert context["goal"] == "Create a modern web application"
        
        # Re-add some data
        self.session_manager.add_shared(self.session_id, "user", "Recovery message")
        assert len(self.session_manager.get_shared_history(self.session_id)) == 1

    @pytest.mark.asyncio
    async def test_context_assembly_edge_cases(self):
        """Test context assembly with edge cases"""
        # Test with minimal agent
        minimal_agent = MockAgent("MinimalAgent", "", "")
        
        ctx = assemble_ctx(
            session_id=self.session_id,
            agent=minimal_agent,
            sessions=self.session_manager,
            mode="chat"
        )
        
        # Should handle missing attributes gracefully
        assert ctx["meta"]["role"] == ""
        assert ctx["meta"]["goal"] == ""
        assert ctx["meta"]["backstory"] == ""
        
        # Test with overrides
        ctx_with_overrides = assemble_ctx(
            session_id=self.session_id,
            agent=minimal_agent,
            sessions=self.session_manager,
            overrides={
                "user_text": "Override text",
                "meta": {"custom": "value"}
            }
        )
        
        assert ctx_with_overrides["user_text"] == "Override text"
        assert ctx_with_overrides["meta"]["custom"] == "value"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
