#!/usr/bin/env python3
"""
Seal HITL Tool - clears HITL latch fields to prevent re-routing on subsequent ticks.
"""

from __future__ import annotations

from typing import Dict, Any
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import (
    get_workflow_task_registry, ToolCallable
)


def build_seal_hitl_tool(config: Dict[str, Any]) -> ToolCallable:
    fields_to_clear = config.get(
        "fields",
        ["user_decision", "hitl_response", "_hitl_seen", "_hitl_completed"],
    )

    async def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
        inputs = ctx.get("inputs", {}) or {}
        updates: Dict[str, Any] = {}
        for key in fields_to_clear:
            # Clear by setting to empty/False; consumers treat absence/empty as cleared
            if key.startswith("_"):
                updates[key] = False
            else:
                updates[key] = ""
        return updates

    return run


get_workflow_task_registry().register("seal_hitl_tool", build_seal_hitl_tool)


