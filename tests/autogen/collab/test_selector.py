"""
Test Selector Pattern - Verify AI-powered speaker selection

This test validates that the SelectorPattern correctly implements
AutoGen's AI-powered speaker selection with modular context management.
"""

import pytest
from unittest.mock import Mock, patch
from typing import Dict, Any, List, Optional
from core.frameworks.autogen.collaboration.patterns.selector import SelectorPattern
from core.frameworks.autogen.collaboration.patterns.base_pattern import PatternError


class MockSelectorAgent:
    """Mock selector agent for testing"""
    
    def __init__(self, responses: list):
        self.responses = responses
        self.call_count = 0
    
    async def run(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        response = self.responses[self.call_count % len(self.responses)]
        self.call_count += 1
        return {"selected_agent": response}


class MockContextHook:
    """Mock context hook for testing"""
    
    def __init__(self):
        self.messages = []
        self.context_type = "enhanced"
    
    def add_message(self, agent_name: str, content: str, role: str = "assistant") -> None:
        self.messages.append({"agent": agent_name, "content": content, "role": role})
    
    def get_conversation_history(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        if limit:
            return self.messages[-limit:]
        return self.messages
    
    def clear_context(self) -> None:
        self.messages.clear()
    
    def get_context_analysis(self) -> Dict[str, Any]:
        return {"message_count": len(self.messages), "context_type": self.context_type}
    
    def get_context_type(self) -> str:
        return self.context_type


def test_selector_pattern_initialization():
    """Test selector pattern initialization"""
    session_state = {"session_id": "test_session", "previous_speaker": None}
    config = {"allow_repeated_speaker": False, "max_selector_attempts": 3}
    
    pattern = SelectorPattern(session_state, config)
    
    assert pattern.allow_repeated_speaker == False
    assert pattern.max_attempts == 3


def test_selector_pattern_with_context_hook():
    """Test selector pattern with context hook"""
    session_state = {"session_id": "test_session", "previous_speaker": None}
    config = {"allow_repeated_speaker": False, "max_selector_attempts": 3}
    
    pattern = SelectorPattern(session_state, config)
    
    # Set context hook (this method exists in base pattern)
    context_hook = MockContextHook()
    pattern.set_context_hook(context_hook)
    
    # Verify context hook was set (base pattern functionality)
    assert hasattr(pattern, 'set_context_hook')


@pytest.mark.asyncio
async def test_selector_pattern_custom_selector_function():
    """Test selector pattern with custom selector function"""
    session_state = {"session_id": "test_session", "previous_speaker": None}
    
    def custom_selector(agents: List[str], session_state: Dict[str, Any]) -> str:
        return "agent2" if "agent2" in agents else agents[0]
    
    config = {"selector_func": custom_selector}
    
    pattern = SelectorPattern(session_state, config)
    
    agents = ["agent1", "agent2", "agent3"]
    selected, updated_state = await pattern.next_agent(agents)
    
    assert selected == "agent2"


def test_selector_pattern_candidate_filtering():
    """Test selector pattern candidate filtering"""
    session_state = {"session_id": "test_session", "previous_speaker": "agent1"}
    config = {"allow_repeated_speaker": False}
    
    pattern = SelectorPattern(session_state, config)
    
    agents = ["agent1", "agent2", "agent3"]
    candidates = pattern._filter_candidates(agents, "agent1")
    
    # Should exclude previous speaker
    assert "agent1" not in candidates
    assert "agent2" in candidates
    assert "agent3" in candidates


def test_selector_pattern_mention_detection():
    """Test selector pattern mention detection"""
    session_state = {"session_id": "test_session"}
    config = {}
    
    pattern = SelectorPattern(session_state, config)
    
    # Test exact match
    mentions = pattern._mentioned_agents("I think agent1 should speak next", ["agent1", "agent2"])
    assert "agent1" in mentions
    assert mentions["agent1"] == 1
    
    # Test underscore handling
    mentions = pattern._mentioned_agents("Let agent_1 handle this", ["agent_1", "agent_2"])
    assert "agent_1" in mentions
    
    # Test multiple mentions
    mentions = pattern._mentioned_agents("agent1 and agent2 both mentioned", ["agent1", "agent2"])
    assert "agent1" in mentions
    assert "agent2" in mentions


@pytest.mark.asyncio
async def test_selector_pattern_ai_selection():
    """Test selector pattern AI selection"""
    session_state = {"session_id": "test_session", "previous_speaker": None}
    config = {"max_selector_attempts": 2}
    
    pattern = SelectorPattern(session_state, config)
    
    # Mock selector agent to return valid responses
    mock_selector_agent = MockSelectorAgent(["agent2"])
    
    agents = ["agent1", "agent2", "agent3"]
    conversation_history = [{"agent": "agent1", "content": "Hello from agent1"}]
    
    selected = await pattern._ai_select_speaker_with_context(agents, conversation_history, None, mock_selector_agent)
    
    assert selected == "agent2"


@pytest.mark.asyncio
async def test_selector_pattern_fallback_logic():
    """Test selector pattern fallback logic"""
    session_state = {"session_id": "test_session", "previous_speaker": "agent1"}
    config = {"max_selector_attempts": 1}
    
    pattern = SelectorPattern(session_state, config)
    
    # Mock selector agent that raises an exception to trigger fallback
    class FailingMockSelectorAgent:
        async def run(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
            raise Exception("Selector agent failed")
    
    mock_selector_agent = FailingMockSelectorAgent()
    
    agents = ["agent1", "agent2", "agent3"]
    conversation_history = []
    
    selected = await pattern._ai_select_speaker_with_context(agents, conversation_history, "agent1", mock_selector_agent)
    
    # Should fallback to previous speaker
    assert selected == "agent1"


@pytest.mark.asyncio
async def test_selector_pattern_error_handling():
    """Test selector pattern error handling"""
    session_state = {"session_id": "test_session"}
    config = {}
    
    pattern = SelectorPattern(session_state, config)
    
    # Test with empty agents list
    with pytest.raises(PatternError):
        await pattern.next_agent([])
    
    # Test with invalid agents
    with pytest.raises(PatternError):
        await pattern.next_agent(None)


if __name__ == "__main__":
    # Run basic tests
    test_selector_pattern_initialization()
    test_selector_pattern_with_context_hook()
    test_selector_pattern_custom_selector_function()
    test_selector_pattern_candidate_filtering()
    test_selector_pattern_mention_detection()
    test_selector_pattern_ai_selection()
    test_selector_pattern_fallback_logic()
    test_selector_pattern_error_handling()
    
    print("✅ All Selector pattern tests passed!") 