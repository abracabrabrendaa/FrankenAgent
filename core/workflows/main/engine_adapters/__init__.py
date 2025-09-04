"""
Engine adapters for workflow execution
Each engine has its own adapter that handles engine-specific logic
"""

from core.workflows.main.engine_adapters.base import BaseEngineAdapter
from core.workflows.main.engine_adapters.autogen_adapter import AutoGenEngineAdapter
from core.workflows.main.engine_adapters.langgraph_adapter import LangGraphEngineAdapter
from core.workflows.main.engine_adapters.crewai_adapter import CrewAIEngineAdapter

__all__ = ["BaseEngineAdapter", "AutoGenEngineAdapter", "LangGraphEngineAdapter", "CrewAIEngineAdapter"]
