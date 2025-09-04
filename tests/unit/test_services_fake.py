#!/usr/bin/env python3
"""
Unit tests for service wrappers - fakes for each service
"""

import pytest
from unittest.mock import Mock, MagicMock
from corev2.services import MemoryService, PromptService, InferenceService, TelemetryService


class TestMemoryService:
    """Test MemoryService wrapper around SessionManager"""
    
    def test_memory_service_initialization(self):
        """Test MemoryService initializes with SessionManager"""
        mock_session_manager = Mock()
        service = MemoryService(mock_session_manager)
        assert service.sessions == mock_session_manager
    
    def test_get_history_with_session_id(self):
        """Test get_history delegates to SessionManager"""
        mock_session_manager = Mock()
        mock_session_manager.get_shared_history.return_value = [{"source": "user", "content": "hello"}]
        mock_session_manager.get_agent_history.return_value = ["user: hello"]
        
        service = MemoryService(mock_session_manager)
        result = service.get_history("test_session", 5)
        
        mock_session_manager.get_shared_history.assert_called_once_with("test_session")
        mock_session_manager.get_agent_history.assert_called_once_with("test_session", "user")
        assert len(result) == 2
    
    def test_get_history_no_session_id(self):
        """Test get_history returns empty list for no session"""
        mock_session_manager = Mock()
        service = MemoryService(mock_session_manager)
        
        result = service.get_history("", 5)
        assert result == []
    
    def test_append_with_session_id(self):
        """Test append delegates to SessionManager"""
        mock_session_manager = Mock()
        service = MemoryService(mock_session_manager)
        
        service.append("test_session", "assistant", "hello there")
        mock_session_manager.add_agent_message.assert_called_once_with("test_session", "assistant", "hello there")
    
    def test_append_no_session_id(self):
        """Test append does nothing for no session"""
        mock_session_manager = Mock()
        service = MemoryService(mock_session_manager)
        
        service.append("", "assistant", "hello there")
        mock_session_manager.add_agent_message.assert_not_called()


class TestPromptService:
    """Test PromptService wrapper around ContextBuilder"""
    
    def test_prompt_service_build(self):
        """Test build delegates to ContextBuilder.inject_context"""
        service = PromptService()
        
        # Mock ContextBuilder.inject_context
        with pytest.MonkeyPatch().context() as m:
            mock_inject = Mock(return_value="injected prompt")
            m.setattr("corev2.agents.context_builder.ContextBuilder.inject_context", mock_inject)
            
            result = service.build(core_prompt="test prompt", ctx={"test": "data"})
            
            mock_inject.assert_called_once_with("test prompt", {"test": "data"})
            assert result == "injected prompt"


class TestInferenceService:
    """Test InferenceService wrapper around LLMSwitchboard"""
    
    def test_inference_service_initialization(self):
        """Test InferenceService initializes with switchboard"""
        with pytest.MonkeyPatch().context() as m:
            mock_switchboard = Mock()
            m.setattr("corev2.services.get_llm_switchboard", lambda: mock_switchboard)
            
            service = InferenceService()
            assert service.switchboard == mock_switchboard
    
    @pytest.mark.asyncio
    async def test_inference_service_call(self):
        """Test call delegates to switchboard.call"""
        mock_switchboard = Mock()
        mock_switchboard.call.return_value = {"content": "test response"}
        
        service = InferenceService()
        service.switchboard = mock_switchboard
        
        result = await service.call("test_agent", "test prompt", "chat", {"temperature": 0.7})
        
        mock_switchboard.call.assert_called_once_with("test_agent", "test prompt", "chat", overrides={"temperature": 0.7})
        assert result == {"content": "test response"}


class TestTelemetryService:
    """Test TelemetryService wrapper around debug logging"""
    
    def test_telemetry_service_emit(self):
        """Test emit delegates to debug.log"""
        service = TelemetryService()
        
        # Mock debug.log
        with pytest.MonkeyPatch().context() as m:
            mock_debug = Mock()
            m.setattr("core.tools.logging.debug.debug", mock_debug)
            
            service.emit("test_event", {"key": "value"})
            
            mock_debug.log.assert_called_once_with("test_event", category="telemetry", key="value")
