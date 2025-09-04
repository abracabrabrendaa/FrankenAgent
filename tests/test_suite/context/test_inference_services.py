#!/usr/bin/env python3
"""
Inference Services Tests

Tests the InferenceService and InferenceResponse functionality including:
- Telemetry separation and hiding
- Metadata preservation
- String-like behavior for parsing
- Service integration
"""

import pytest
from unittest.mock import Mock, patch
from core.agents.core.services import InferenceService, InferenceResponse
from typing import cast


class TestInferenceResponse:
    """Test InferenceResponse telemetry separation and string behavior"""
    
    def test_inference_response_hides_telemetry(self):
        """Test that telemetry is preserved but not leaked in user payload"""
        r = InferenceResponse(
            content="ok", 
            metadata={"model": "gpt-4"}, 
            telemetry={"tokens_prompt": 10, "cost_estimate": 0.001}
        )
        
        payload = r.to_user_payload()
        
        # Should contain content and safe metadata
        assert "content" in payload
        assert payload["content"] == "ok"
        assert "metadata" in payload
        assert payload["metadata"]["model"] == "gpt-4"
        
        # Should NOT contain telemetry
        assert "telemetry" not in payload
        assert "tokens_prompt" not in payload
        assert "cost_estimate" not in payload

    def test_inference_response_preserves_telemetry_internally(self):
        """Test that telemetry is preserved internally but not accessible via to_user_payload"""
        r = InferenceResponse(
            content="test response",
            metadata={"provider": "openai"},
            telemetry={
                "tokens_prompt": 50,
                "tokens_completion": 25,
                "cost_estimate": 0.002,
                "latency_ms": 1500
            }
        )
        
        # Telemetry should be accessible internally
        assert r.telemetry["tokens_prompt"] == 50
        assert r.telemetry["tokens_completion"] == 25
        assert r.telemetry["cost_estimate"] == 0.002
        assert r.telemetry["latency_ms"] == 1500
        
        # But not in user payload
        payload = r.to_user_payload()
        assert "tokens_prompt" not in payload
        assert "cost_estimate" not in payload

    def test_inference_response_string_behavior(self):
        """Test that InferenceResponse still acts like a string"""
        r = InferenceResponse("hello world", {"model": "test"}, {"tokens": 10})
        
        # String operations should work
        assert str(r) == "hello world"
        assert r.upper() == "HELLO WORLD"
        assert r.lower() == "hello world"
        assert r.strip() == "hello world"
        assert len(r) == 11
        assert "hello" in r

    def test_inference_response_metadata_access(self):
        """Test that metadata is accessible via dict-like methods"""
        r = InferenceResponse(
            content="test",
            metadata={"model": "gpt-4", "provider": "openai"},
            telemetry={"cost": 0.001}
        )
        
        # Metadata should be accessible
        assert r["model"] == "gpt-4"
        assert r.get("provider") == "openai"
        assert "model" in r.keys()
        assert ("content", "test") in list(r.items())
        
        # Telemetry should not be accessible via these methods
        assert "cost" not in r.keys()
        assert r.get("cost") is None

    def test_inference_response_empty_fields(self):
        """Test InferenceResponse with minimal data"""
        r = InferenceResponse("minimal")
        
        # Should have empty defaults
        assert r.metadata == {}
        assert r.telemetry == {}
        
        # User payload should only contain content
        payload = r.to_user_payload()
        assert payload == {"content": "minimal"}
        assert "metadata" not in payload
        assert "telemetry" not in payload


class TestInferenceService:
    """Test InferenceService telemetry separation and operation handling"""
    
    @pytest.mark.asyncio
    async def test_inference_service_separates_telemetry(self):
        """Test that InferenceService properly separates safe metadata from telemetry"""
        
        # Mock the switchboard to return a result with token data
        mock_switchboard = Mock()
        mock_switchboard.call.return_value = {
            "content": "Hello, world!",
            "model": "gpt-4",
            "provider": "openai",
            "tokens_prompt": 25,
            "tokens_completion": 15,
            "cost_estimate": 0.003,
            "latency_ms": 1200
        }
        
        # Create InferenceService with mocked switchboard
        with patch('core.agents.core.services.get_llm_switchboard', return_value=mock_switchboard):
            service = InferenceService()
            
            # Call the service
            result = await service.call("test_agent", "Hello", "chat")
            
            # Type assertion: for chat operations, we expect InferenceResponse
            assert isinstance(result, InferenceResponse)
            result = cast(InferenceResponse, result)
            
            # Verify we got an InferenceResponse
            assert hasattr(result, 'content')
            assert hasattr(result, 'metadata')
            assert hasattr(result, 'telemetry')
            
            # Verify content
            assert result.content == "Hello, world!"
            
            # Verify safe metadata (user-visible)
            assert result.metadata["model"] == "gpt-4"
            assert result.metadata["provider"] == "openai"
            assert "tokens_prompt" not in result.metadata
            assert "cost_estimate" not in result.metadata
            
            # Verify telemetry (internal-only)
            assert result.telemetry["tokens_prompt"] == 25
            assert result.telemetry["tokens_completion"] == 15
            assert result.telemetry["cost_estimate"] == 0.003
            assert result.telemetry["latency_ms"] == 1200
            assert result.telemetry["raw_model"] == "gpt-4"
            assert result.telemetry["raw_provider"] == "openai"

    @pytest.mark.asyncio
    async def test_inference_service_user_payload_hides_telemetry(self):
        """Test that to_user_payload() properly hides telemetry data"""
        
        # Mock the switchboard
        mock_switchboard = Mock()
        mock_switchboard.call.return_value = {
            "content": "Test response",
            "model": "gpt-3.5-turbo",
            "provider": "anthropic",
            "tokens_prompt": 50,
            "tokens_completion": 30,
            "cost_estimate": 0.005
        }
        
        with patch('core.agents.core.services.get_llm_switchboard', return_value=mock_switchboard):
            service = InferenceService()
            result = await service.call("test_agent", "Test", "chat")
            
            # Type assertion: for chat operations, we expect InferenceResponse
            assert isinstance(result, InferenceResponse)
            result = cast(InferenceResponse, result)
            
            # Get user payload
            user_payload = result.to_user_payload()
            
            # Should contain content and safe metadata
            assert user_payload["content"] == "Test response"
            assert "metadata" in user_payload
            assert user_payload["metadata"]["model"] == "gpt-3.5-turbo"
            assert user_payload["metadata"]["provider"] == "anthropic"
            
            # Should NOT contain telemetry
            assert "telemetry" not in user_payload
            assert "tokens_prompt" not in user_payload
            assert "tokens_completion" not in user_payload
            assert "cost_estimate" not in user_payload

    @pytest.mark.asyncio
    async def test_inference_service_non_chat_operations(self):
        """Test that non-chat operations return results as-is"""
        
        mock_switchboard = Mock()
        mock_switchboard.call.return_value = {
            "embedding": [0.1, 0.2, 0.3],
            "tokens_used": 10
        }
        
        with patch('core.agents.core.services.get_llm_switchboard', return_value=mock_switchboard):
            service = InferenceService()
            result = await service.call("test_agent", "Test text", "embed")
            
            # Type assertion: for non-chat operations, we expect dict
            assert isinstance(result, dict)
            result = cast(dict, result)
            
            # Should return the raw result, not InferenceResponse
            assert not hasattr(result, 'to_user_payload')
            assert result["embedding"] == [0.1, 0.2, 0.3]
            assert result["tokens_used"] == 10

    @pytest.mark.asyncio
    async def test_inference_service_streaming_operations(self):
        """Test that streaming operations return results as-is"""
        
        mock_switchboard = Mock()
        mock_switchboard.call.return_value = Mock()  # Mock async generator
        
        with patch('core.agents.core.services.get_llm_switchboard', return_value=mock_switchboard):
            service = InferenceService()
            result = await service.call("test_agent", "Test prompt", "stream")
            
            # Type assertion: for streaming operations, we expect async generator
            assert not isinstance(result, InferenceResponse)
            # The Mock object might have arbitrary attributes, so we check the type instead
            assert type(result) != InferenceResponse

    @pytest.mark.asyncio
    async def test_inference_service_with_defaults(self):
        """Test InferenceService with default configuration"""
        
        mock_switchboard = Mock()
        mock_switchboard.call.return_value = {
            "content": "Default response",
            "model": "gpt-4",
            "provider": "openai"
        }
        
        # Create service with defaults
        defaults = {"model": "gpt-4", "temperature": 0.7}
        service = InferenceService(defaults=defaults)
        
        with patch('core.agents.core.services.get_llm_switchboard', return_value=mock_switchboard):
            result = await service.call("test_agent", "Test", "chat")
            
            # Should return InferenceResponse
            assert isinstance(result, InferenceResponse)
            assert result.content == "Default response"

    @pytest.mark.asyncio
    async def test_inference_service_overrides(self):
        """Test that operation overrides take precedence over defaults"""
        
        mock_switchboard = Mock()
        mock_switchboard.call.return_value = {
            "content": "Overridden response",
            "model": "gpt-3.5-turbo",
            "provider": "anthropic"
        }
        
        # Create service with defaults
        defaults = {"model": "gpt-4", "temperature": 0.7}
        service = InferenceService(defaults=defaults)
        
        # Override with operation-specific settings
        overrides = {"model": "gpt-3.5-turbo", "temperature": 0.9}
        
        with patch('core.agents.core.services.get_llm_switchboard', return_value=mock_switchboard):
            result = await service.call("test_agent", "Test", "chat", overrides=overrides)
            
            # Should return InferenceResponse with overridden settings
            assert isinstance(result, InferenceResponse)
            assert result.content == "Overridden response"


if __name__ == "__main__":
    pytest.main([__file__])
