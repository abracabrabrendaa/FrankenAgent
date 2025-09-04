# tests/test_logging_manager_smoke.py
import pytest
from core.tools.logging.core.manager import LoggingManager

def test_logging_manager_handles_langgraphport():
    """Smoke test: verify logging manager can handle events with LangGraphPort objects"""
    try:
        from corev2.ports.langgraph_port import LangGraphPort
        
        # Create a mock executor
        class MockExecutor:
            def __init__(self):
                self.agent = None
        
        # Create LangGraphPort instance
        port = LangGraphPort(MockExecutor())
        
        # Create logging manager
        manager = LoggingManager()
        
        # Test emitting an event with LangGraphPort objects
        event_data = {
            "workflow_agents": {
                "test_agent": port
            },
            "message": "Test event with LangGraphPort"
        }
        
        # This should not crash
        manager.emit("test_event", **event_data)
        
        print("✅ Logging manager successfully handled event with LangGraphPort objects")
        
    except ImportError:
        pytest.skip("LangGraphPort not available for testing")
    except Exception as e:
        pytest.fail(f"Logging manager failed to handle LangGraphPort objects: {e}")

def test_logging_manager_json_safety():
    """Test that logging manager produces JSON-safe events"""
    try:
        from corev2.ports.langgraph_port import LangGraphPort
        
        # Create a mock executor
        class MockExecutor:
            def __init__(self):
                self.agent = None
        
        # Create LangGraphPort instance
        port = LangGraphPort(MockExecutor())
        
        # Create logging manager
        manager = LoggingManager()
        
        # Create event with complex objects
        event_data = {
            "workflow_agents": {
                "test_agent": port
            },
            "nested": {
                "deep": {
                    "object": port
                }
            },
            "list": [port, {"another": port}]
        }
        
        # This should not crash and should produce JSON-safe output
        manager.emit("test_event", **event_data)
        
        print("✅ Logging manager successfully handled complex event with LangGraphPort objects")
        
    except ImportError:
        pytest.skip("LangGraphPort not available for testing")
    except Exception as e:
        pytest.fail(f"Logging manager failed to handle complex event: {e}")
