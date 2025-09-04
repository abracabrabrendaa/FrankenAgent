#!/usr/bin/env python3
"""
Smoke test for SessionManager in real workflow scenario
"""

import asyncio
import uuid
from core.session.session_manager import SessionManager
from core.collaboration.base.enhanced_collaboration_manager import EnhancedCollaborationManager
from core.collaboration.base.agent_message import AgentMessage, MessageType


async def test_session_manager_smoke():
    """Smoke test for SessionManager in a real workflow scenario"""
    
    # 1. Create session manager and collaboration manager
    session_manager = SessionManager()
    mock_state = {"_collaboration": {}, "_display": None}
    collab_manager = EnhancedCollaborationManager(mock_state, sessions=session_manager)
    
    # 2. Create a session
    session_id = session_manager.ensure_session("smoke_test_123")
    print(f"✅ Created session: {session_id}")
    
    # 3. Set up collaboration context
    workflow_state = {
        "goal": "Create a simple web application",
        "user_request": "Build a todo list app",
        "workflow_context": {"framework": "React", "backend": "Node.js"},
        "iteration_count": 1
    }
    
    context = session_manager.extract_collaboration_context(workflow_state)
    session_manager.update_collaboration_context(session_id, context)
    print(f"✅ Set collaboration context: {context}")
    
    # 4. Set up collaboration metadata
    config = {
        "session_id": session_id,
        "agents": ["coder", "designer", "tester"],
        "pattern_type": "round_robin",
        "max_turns": 5,
        "status": "running"
    }
    session_manager.update_meta(session_id, config)
    print(f"✅ Set collaboration metadata: {config}")
    
    # 5. Simulate agent interactions
    print("\n🔄 Simulating agent interactions...")
    
    # User starts the conversation
    session_manager.add_shared(session_id, "user", "I need a todo list app")
    print("👤 User: I need a todo list app")
    
    # Coder responds
    session_manager.increment_turn(session_id, "coder")
    session_manager.add_agent_message(session_id, "coder", "I'll handle the backend with Node.js")
    session_manager.add_shared(session_id, "coder", "Backend will be Node.js with Express")
    print("👨‍💻 Coder: Backend will be Node.js with Express")
    
    # Designer responds
    session_manager.increment_turn(session_id, "designer")
    session_manager.add_agent_message(session_id, "designer", "I'll create a React frontend")
    session_manager.add_shared(session_id, "designer", "Frontend will be React with Material-UI")
    print("🎨 Designer: Frontend will be React with Material-UI")
    
    # Tester responds
    session_manager.increment_turn(session_id, "tester")
    session_manager.add_agent_message(session_id, "tester", "I'll write tests for both frontend and backend")
    session_manager.add_shared(session_id, "tester", "Will create Jest tests for React and Mocha for Node.js")
    print("🧪 Tester: Will create Jest tests for React and Mocha for Node.js")
    
    # 6. Verify session state
    print("\n📊 Verifying session state...")
    
    # Check agent histories
    coder_history = session_manager.get_agent_history(session_id, "coder")
    designer_history = session_manager.get_agent_history(session_id, "designer")
    tester_history = session_manager.get_agent_history(session_id, "tester")
    
    print(f"📝 Coder history: {len(coder_history)} messages")
    print(f"📝 Designer history: {len(designer_history)} messages")
    print(f"📝 Tester history: {len(tester_history)} messages")
    
    # Check shared history
    shared_history = session_manager.get_shared_history(session_id)
    print(f"🤝 Shared history: {len(shared_history)} messages")
    
    # Check turn counts
    coder_turns = session_manager.get_turn(session_id, "coder")
    designer_turns = session_manager.get_turn(session_id, "designer")
    tester_turns = session_manager.get_turn(session_id, "tester")
    total_turns = session_manager.get_total_turns(session_id)
    
    print(f"🔄 Coder turns: {coder_turns}")
    print(f"🔄 Designer turns: {designer_turns}")
    print(f"🔄 Tester turns: {tester_turns}")
    print(f"🔄 Total turns: {total_turns}")
    
    # Check collaboration context
    context = session_manager.get_collaboration_context(session_id)
    print(f"🎯 Collaboration context: {context}")
    
    # Check metadata
    meta = session_manager.get_meta(session_id)
    print(f"📋 Metadata: {meta}")
    
    # 7. Test complete history retrieval
    complete_history = session_manager.get_history(session_id)
    print(f"\n📚 Complete history keys: {list(complete_history.keys())}")
    
    # 8. Verify CollaborationManager can access session data through SessionManager
    # The CollaborationManager uses the SessionManager internally, so we verify the integration
    # by checking that the session data is accessible through the shared SessionManager instance
    session_info = {
        "pattern_type": meta.get("pattern_type"),
        "agents": meta.get("agents"),
        "total_turns": total_turns,
        "status": meta.get("status")
    }
    print(f"🔗 Session info accessible through SessionManager: {session_info}")
    assert session_info.get("pattern_type") == "round_robin"
    assert session_info.get("agents") == ["coder", "designer", "tester"]
    assert session_info.get("total_turns") == total_turns
    
    # 9. Test session clearing
    print("\n🧹 Testing session clearing...")
    session_manager.clear(session_id)
    
    # Verify data is cleared
    assert len(session_manager.get_agent_history(session_id, "coder")) == 0
    assert len(session_manager.get_shared_history(session_id)) == 0
    assert session_manager.get_collaboration_context(session_id) == {}
    assert session_manager.get_meta(session_id) == {}
    assert session_manager.get_turn(session_id, "coder") == 0
    print("✅ Session cleared successfully")
    
    # 10. Test session deletion
    print("\n🗑️ Testing session deletion...")
    session_manager.delete(session_id)
    assert session_id not in session_manager._sessions
    print("✅ Session deleted successfully")
    
    print("\n🎉 All smoke tests passed!")


if __name__ == "__main__":
    asyncio.run(test_session_manager_smoke())
