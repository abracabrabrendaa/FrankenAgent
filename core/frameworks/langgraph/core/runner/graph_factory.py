#!/usr/bin/env python3
from __future__ import annotations

from typing import Any, Set


class GraphFactory:
    def __init__(self, loader, tool_registrar=None):
        self._loader = loader
        # tool_registrar kept for backward compatibility but no longer used

    def load_config(self, workflow_name: str):
        return self._loader.load_workflow(workflow_name)

    def build(self, cfg, *, checkpointer, interrupt_before=None, interrupt_after=None):
        from core.frameworks.langgraph.core.graph.graph_builder import build_graph
        return build_graph(
            cfg,
            checkpointer=checkpointer,
            interrupt_before=interrupt_before,
            interrupt_after=interrupt_after,
        )


