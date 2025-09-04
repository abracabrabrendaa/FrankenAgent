from typing import Any, Dict, List, Tuple

class DummyInterrupt:
    def __init__(self, value: Dict[str, Any]):
        self.value = value

class AppSpy:
    """
    Minimal 'app' with an async ainvoke that returns preloaded results
    and records all calls. You control each return step-by-step in tests.
    """
    def __init__(self, scripted_returns: List[Dict[str, Any]]):
        self.scripted_returns = list(scripted_returns)
        self.calls: List[Tuple[Any, Dict[str, Any]]] = []

    async def ainvoke(self, arg, config: Dict[str, Any]):
        self.calls.append((arg, config))
        if not self.scripted_returns:
            raise RuntimeError("AppSpy: no scripted return left")
        return self.scripted_returns.pop(0)
    
    async def aget_state(self, config: Dict[str, Any]):
        """Mock aget_state method that LangGraph expects"""
        thread_id = config.get("configurable", {}).get("thread_id")
        
        # For test threads that have been "started", return a mock state
        if thread_id in ["T2"]:  # Thread that should exist for resume test
            class MockState:
                def __init__(self):
                    self.values = {"test": "state"}
                    self.next = []  # Empty means not paused
            return MockState()
        
        # Return None for new threads
        return None
