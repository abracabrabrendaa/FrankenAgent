#!/usr/bin/env python3
"""
Test LLM Switchboard - Verify flow-through routing works correctly
"""

import pytest
from typing import AsyncGenerator, Dict, Any, cast
from unittest.mock import Mock, patch, AsyncMock
from core.tools.core.llm_switchboard import LLMSwitchboard, get_llm_switchboard


class TestLLMSwitchboard:
    """Test the LLM Switchboard flow-through routing"""
    
    def test_switchboard_initialization(self):
        """Test switchboard initializes correctly"""
        switchboard = LLMSwitchboard()
        assert switchboard.chat_router is not None
        assert switchboard.logger is not None
    
    def test_get_llm_switchboard_convenience_function(self):
        """Test convenience function returns configured switchboard"""
        switchboard = get_llm_switchboard()
        assert isinstance(switchboard, LLMSwitchboard)
    
    @patch('core.tools.core.llm_switchboard.LLMRouter')
    def test_chat_routing(self, mock_router_class):
        """Test chat requests route to chat router"""
        # Setup mock
        mock_router = Mock()
        mock_router.call.return_value = {"content": "test response", "provider": "mock"}
        mock_router_class.return_value = mock_router
        
        # Create switchboard and test
        switchboard = LLMSwitchboard()
        result = switchboard.chat("test_agent", "test prompt", "test context")
        
        # Verify routing
        mock_router.call.assert_called_once_with("test_agent", "test prompt", "test context", None)
        assert result["content"] == "test response"
    
    @patch('core.tools.core.llm_switchboard.LLMRouter')
    def test_embed_routing(self, mock_router_class):
        """Test embedding requests route to embedding router"""
        # Setup mock
        mock_router = Mock()
        mock_router.embed.return_value = {"embedding": [0.1, 0.2, 0.3]}
        mock_router_class.return_value = mock_router
        
        # Create switchboard and test
        switchboard = LLMSwitchboard()
        result = switchboard.embed("test_agent", "test text")
        
        # Verify routing
        mock_router.embed.assert_called_once_with("test_agent", "test text", None)
        assert result["embedding"] == [0.1, 0.2, 0.3]
    
    @patch('core.tools.core.streaming_router.stream_model_events')
    def test_stream_routing(self, mock_stream):
        """Test streaming requests route to streaming router"""
        # Setup mock
        mock_stream.return_value = ["chunk1", "chunk2"]
        
        # Create switchboard and test
        switchboard = LLMSwitchboard()
        result = switchboard.stream("test_agent", "test prompt", "test context")
        
        # Verify routing - should go through stream_with_telemetry now
        assert hasattr(result, '__aiter__')
        # Don't try to convert async generator to list in test
        assert result is not None
    
    def test_invalid_operation(self):
        """Test switchboard rejects invalid operations"""
        switchboard = LLMSwitchboard()
        
        with pytest.raises(ValueError, match="Unknown operation: invalid"):
            switchboard.call("test_agent", "test content", "invalid")
    
    def test_get_available_providers(self):
        """Test provider list retrieval"""
        with patch('core.llms.provider_factory.LLMProviderFactory') as mock_factory:
            mock_factory.get_available_chat_providers.return_value = ["openai", "anthropic"]
            switchboard = LLMSwitchboard()
            providers = switchboard.get_available_providers()
            assert providers == ["openai", "anthropic"]
    
    def test_get_agent_profile(self):
        """Test agent profile retrieval"""
        with patch('core.llms.config_manager.LLMConfigManager') as mock_manager:
            mock_manager.get_profile.return_value = {"model": "gpt-4", "provider": "openai"}
            switchboard = LLMSwitchboard()
            profile = switchboard.get_agent_profile("test_agent")
            assert profile["model"] == "gpt-4"
            assert profile["provider"] == "openai"
    
    @pytest.mark.asyncio
    async def test_chat_emits_once(self):
        """Test that chat operations emit exactly one llm_response event"""
        switchboard = LLMSwitchboard()
        
        # Mock the router to return a result with telemetry data
        mock_result = {
            "content": "ok",
            "model": "gpt-4",
            "provider": "openai",
            "tokens_prompt": 10,
            "tokens_completion": 5,
            "cost_estimate": 0.001
        }
        
        with patch.object(switchboard.chat_router, 'call', return_value=mock_result):
            with patch.object(switchboard.logger, 'emit') as mock_emit:
                # Use call method to get both events: llm_switchboard + llm_response
                result = switchboard.call("AgentA", "hi", "chat")
                
                # Verify the result is returned
                assert result == mock_result
                
                # Verify both events are emitted: llm_switchboard and llm_response
                assert mock_emit.call_count == 2
                
                # Verify llm_switchboard event
                mock_emit.assert_any_call(
                    "llm_switchboard",
                    operation="chat",
                    agent_name="AgentA"
                )
                
                # Verify llm_response event
                mock_emit.assert_any_call(
                    "llm_response",
                    agent_name="AgentA",
                    model="gpt-4",
                    provider="openai",
                    status="success",
                    tokens_prompt=10,
                    tokens_completion=5,
                    cost_estimate=0.001
                )
    
    @pytest.mark.asyncio
    async def test_stream_emits_once(self):
        """Test that stream operations emit exactly one llm_response event"""
        switchboard = LLMSwitchboard()
        
        # Mock the streaming response
        async def mock_stream():
            yield {"text": "a", "usage": {"prompt_tokens": 5, "completion_tokens": 2, "cost_estimate": 0.0002, "model": "gpt-4", "provider": "openai"}}
            yield {"text": "b", "usage": {"prompt_tokens": 0, "completion_tokens": 3, "cost_estimate": 0.0001}}
        
        # Mock the streaming router directly
        with patch('core.tools.core.streaming_router.stream_model_events', return_value=mock_stream()):
            with patch.object(switchboard.logger, 'emit') as mock_emit:
                # Use call method to get both events: llm_switchboard + llm_response
                result = switchboard.call("AgentB", "hi", "stream")
                assert hasattr(result, '__aiter__')
                
                # Consume the generator to trigger the finally block and telemetry emission
                chunks = []
                # Type assertion since we know this is a stream operation
                stream_result = cast(AsyncGenerator[Dict[str, Any], None], result)
                async for chunk in stream_result:
                    chunks.append(chunk)
                
                # Verify both events are emitted: llm_switchboard and llm_response
                assert mock_emit.call_count == 2
                
                # Verify llm_switchboard event
                mock_emit.assert_any_call(
                    "llm_switchboard",
                    operation="stream",
                    agent_name="AgentB"
                )
                
                # Verify llm_response event was emitted (we'll just check it exists)
                llm_response_calls = [call for call in mock_emit.call_args_list if call[0][0] == "llm_response"]
                assert len(llm_response_calls) == 1
    
    @pytest.mark.asyncio
    async def test_collect_emits_telemetry(self):
        """Test that collect helper properly consumes stream and emits telemetry"""
        switchboard = LLMSwitchboard()
        
        # Mock the streaming response
        async def mock_stream():
            yield {"text": "a", "usage": {"prompt_tokens": 5, "completion_tokens": 2, "cost_estimate": 0.0002, "model": "gpt-4", "provider": "openai"}}
            yield {"text": "b", "usage": {"prompt_tokens": 0, "completion_tokens": 3, "cost_estimate": 0.0001}}
        
        # Mock the streaming router directly
        with patch('core.tools.core.streaming_router.stream_model_events', return_value=mock_stream()):
            with patch.object(switchboard.logger, 'emit') as mock_emit:
                # Use collect helper to get both events: llm_switchboard + llm_response
                result = await switchboard.collect("AgentC", "hi")
                
                # Verify the result is collected
                assert result["content"] == "ab"
                
                # Verify both events are emitted: llm_switchboard and llm_response
                assert mock_emit.call_count == 2
                
                # Verify llm_switchboard event
                mock_emit.assert_any_call(
                    "llm_switchboard",
                    operation="stream",
                    agent_name="AgentC"
                )
                
                # Verify llm_response event was emitted
                llm_response_calls = [call for call in mock_emit.call_args_list if call[0][0] == "llm_response"]
                assert len(llm_response_calls) == 1


if __name__ == "__main__":
    pytest.main([__file__])
