#!/usr/bin/env python3
"""
Enhanced tool to increment iteration_count and accumulate refinement notes.
Implements proper refinement note accumulation across iterations.
"""

from __future__ import annotations

from typing import Dict, Any
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import (
    get_workflow_task_registry, ToolCallable
)

def extract_nested_value(data: Dict[str, Any], key_path: str, default: Any = None) -> Any:
    """
    Extract value from nested dictionary using dot notation.
    Example: extract_nested_value(data, "resume.refinement_notes")
    """
    keys = key_path.split('.')
    current = data
    
    for key in keys:
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            return default
    return current

def build_bump_iteration_tool(config: Dict[str, Any]) -> ToolCallable:
    async def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
        inputs = ctx.get("inputs", {})
        
        # Try to extract values from nested structures
        iteration = int(extract_nested_value(inputs, "iteration_count", 0) or 0) + 1
        current_notes = extract_nested_value(inputs, "refinement_notes", "")
        
        # Also check for nested resume command structure
        if not current_notes:
            current_notes = extract_nested_value(inputs, "resume.refinement_notes", "")
        
        # Get existing refinement history
        existing_history = extract_nested_value(inputs, "refinement_history", [])
        if not isinstance(existing_history, list):
            existing_history = []
        
        # Accumulate refinement notes into running history
        new_history = list(existing_history)
        if current_notes and current_notes.strip():
            new_history.append(current_notes.strip())
        
        # Build aggregated notes with separators
        aggregated_notes = "\n\n---\n\n".join(new_history) if new_history else ""
        
        updates = {
            "iteration_count": iteration,
            "refinement_history": new_history,
            "refinement_notes": aggregated_notes,
        }
    
        return updates
    
    return run

get_workflow_task_registry().register("bump_iteration_tool", build_bump_iteration_tool)


