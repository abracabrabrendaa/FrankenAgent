#!/usr/bin/env python3
"""
LangGraph v0.6 Adapter – builds assistants from existing config → graph compiler

Keeps node registry and wrappers intact while enabling threads/checkpointing.
"""

from __future__ import annotations

from typing import Dict, Any

from langgraph.checkpoint.sqlite import SqliteSaver

from core.workflows.main.utils.workflow_config import WorkflowConfigLoader, WorkflowConfig
from core.frameworks.langgraph.core.graph.graph_builder import build_graph


class LGAssistantRegistry:
    """Build and register LangGraph assistants from project workflow configs."""

    def __init__(self, db_url: str = "sqlite:///./.lg_ckpt.db"):
        # Persistent checkpointer (threads, resume, time-travel)
        self._ckpt = SqliteSaver.from_conn_string(db_url)
        self._loader = WorkflowConfigLoader()
        self._assistants: Dict[str, Any] = {}

    def build_assistant(self, workflow_name: str):
        """Compile a workflow into a LangGraph assistant and cache it."""
        cfg: WorkflowConfig = self._loader.load_workflow(workflow_name)
        graph = build_graph(cfg, checkpointer=self._ckpt)
        self._assistants[workflow_name] = graph
        return graph

    def get_assistants(self) -> Dict[str, Any]:
        """Return a copy of assistant mapping for server registration."""
        return dict(self._assistants)



