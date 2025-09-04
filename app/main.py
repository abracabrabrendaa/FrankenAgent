#!/usr/bin/env python3
"""
FastAPI entrypoint exposing LangGraph assistants built from project configs.
Run with: `langgraph dev` (Studio + Server) or any ASGI server.
"""

from __future__ import annotations

from fastapi import FastAPI
from core.frameworks.langgraph.utils.langgraph_server import create_app

from core.frameworks.langgraph.utils.lg_adapter import LGAssistantRegistry


registry = LGAssistantRegistry()

# Register assistants you want exposed via Server
try:
    registry.build_assistant("agent_creation_with_hitl")
except Exception:
    # Keep server boot resilient if a single assistant fails to build
    pass

app: FastAPI = create_app(
    assistants=registry.get_assistants(),
)



