# tests/conftest.py
import pytest
from tests.helpers.test_utils import TraceSink

@pytest.fixture
def event_bus_factory():
    """Factory for creating EventBus instances with register_sink method"""
    from core.tools.logging.core.manager import LoggingManager
    
    def _create_bus():
        # Create a fresh LoggingManager for each test
        manager = LoggingManager()
        # Create a wrapper that provides the custom functionality
        class TestEventBus:
            def __init__(self, manager):
                self.manager = manager
                self._manager = manager  # Keep reference to original
            
            def register_sink(self, sink, priority=100, is_sync=False, enable_circuit_breaker=False):
                self.manager.sink_manager.register_sink(sink, priority, is_sync, enable_circuit_breaker)
            
            async def custom_emit(self, event):
                # For async sinks, we need to handle them properly
                # Process sync sinks first
                for sink_reg in self.manager.sink_manager._registered_sinks:
                    if sink_reg.is_sync:
                        try:
                            sink_reg.sink.handle(event)
                        except Exception as e:
                            import logging
                            logging.error(f"Sync sink failed: {e}")
                
                # Then process async sinks
                for sink_reg in self.manager.sink_manager._registered_sinks:
                    if not sink_reg.is_sync:
                        try:
                            maybe_coro = sink_reg.sink.handle(event)
                            if hasattr(maybe_coro, "__await__"):
                                await maybe_coro
                        except Exception as e:
                            import logging
                            logging.error(f"Async sink failed: {e}")
            
            # Proxy other methods to the original manager
            def __getattr__(self, name):
                return getattr(self.manager, name)
        
        return TestEventBus(manager)
    
    return _create_bus

@pytest.fixture
def sequencer_factory():
    """Factory for creating ThreadSequencer instances"""
    from core.display.sequencer import ThreadSequencer
    
    def _create_sequencer():
        return ThreadSequencer(max_queue_size=1000)
    
    return _create_sequencer

@pytest.fixture
def display_registry_with_categories():
    """Mock display registry that returns renderer and ordered flag"""
    from core.display.registry import get_renderer, get_ordering
    
    def _resolve(event, categories):
        renderer = get_renderer(event["event_type"], "default")
        ordered = get_ordering(event["event_type"])
        return (renderer, ordered)
    
    return _resolve

@pytest.fixture
def bus_with_display_and_json_sinks():
    """Create bus with DisplaySink and JsonSink plus trace taps"""
    from core.tools.logging.core.manager import LoggingManager
    from core.tools.logging.sinks.display_sink import DisplaySink
    from core.tools.logging.sinks.json_file_sink import EnhancedJsonFileSink
    
    # Create fresh manager
    manager = LoggingManager()
    
    # Create trace sinks
    display_trace = TraceSink("display_trace")
    json_trace = TraceSink("json_trace")
    
    # Create real sinks
    display_sink = DisplaySink(variant_pref=["console"])
    import tempfile
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False)
    temp_file.close()
    json_sink = EnhancedJsonFileSink(file_path=temp_file.name)  # Temporary file for testing
    
    # Register with proper priorities (display first, json second)
    manager.register_sink(display_trace, priority=9, is_sync=True)  # tap before display
    manager.register_sink(display_sink, priority=10, is_sync=True)   # display sink
    manager.register_sink(json_sink, priority=20, is_sync=True)      # json sink
    manager.register_sink(json_trace, priority=21, is_sync=True)     # tap after json
    
    # Create a wrapper that provides the custom functionality
    class TestEventBus:
        def __init__(self, manager):
            self.manager = manager
            self._manager = manager  # Keep reference to original
        
        async def custom_emit(self, event):
            self.manager.sink_manager.dispatch(event)
        
        # Proxy other methods to the original manager
        def __getattr__(self, name):
            return getattr(self.manager, name)
    
    return TestEventBus(manager), display_trace, json_trace

@pytest.fixture
def node_type_registry():
    """Factory for creating NodeTypeRegistry instances"""
    from core.frameworks.langgraph.node_types.base.node_type_registry import NodeTypeRegistry
    
    def _create_registry():
        return NodeTypeRegistry()
    
    return _create_registry

@pytest.fixture
def mock_agent():
    """Create a mock agent for testing"""
    from unittest.mock import Mock
    
    agent = Mock()
    agent.name = "test_agent"
    agent.role = "tester"
    agent.goal = "test functionality"
    
    # Mock async methods
    agent.run = Mock()
    agent.run.return_value = {"output": "test result"}
    
    return agent

@pytest.fixture
def mock_workflow_state():
    """Create a mock workflow state for testing"""
    return {
        "input": "test input",
        "user_request": "test request",
        "workflow_context": "test workflow",
        "_collaboration": {},
        "_workflow_agents": {},
        "iteration_count": 0
    }
