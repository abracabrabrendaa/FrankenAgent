#!/usr/bin/env python3
"""
State Schema Builder for LangGraph Workflows
Builds dynamic schemas based on workflow configuration
"""

from __future__ import annotations
from typing import Any, Dict, List, Annotated, Type
from core.workflows.main.utils.workflow_config import WorkflowConfig

# LangGraph message handling - simplified for now
# We'll use Any type for messages to avoid type conflicts

def list_append(a: List[Any], b: Any) -> List[Any]:
    """Append to list - for logs and collections"""
    if isinstance(b, list):
        return a + b
    return a + [b]


def max_value(a: int, b: int) -> int:
    """Take the maximum value - for iteration counts"""
    return max(a, b)


def last_write_wins(a: Dict[str, Any], b: Dict[str, Any]) -> Dict[str, Any]:
    """Simple overwrite - for single-writer fields"""
    return {**(a or {}), **b}


def string_last_write_wins(a: str, b: str) -> str:
    """Simple overwrite for string fields"""
    return b


def any_last_write_wins(a: Any, b: Any) -> Any:
    """Simple overwrite for any type fields"""
    return b


def dict_merge(a: Dict[str, Any], b: Dict[str, Any]) -> Dict[str, Any]:
    """Merge dictionaries - for metadata fields"""
    return {**(a or {}), **b}


def add_messages(a: List[Any], b: List[Any]) -> List[Any]:
    """
    Add messages reducer for LangGraph ToolNode compatibility.
    Merges message lists while preserving order and handling both single messages and lists.
    """
    if not a:
        a = []
    if not b:
        b = []
    
    # Handle single message case
    if not isinstance(a, list):
        a = [a]
    if not isinstance(b, list):
        b = [b]
    
    # Merge and return
    return a + b


def build_dynamic_workflow_state_schema(config: WorkflowConfig) -> Type:
    """
    Dynamically build a TypedDict schema for LangGraph 0.5+ based on node output declarations.
    
    This function creates a schema that satisfies LangGraph's internal key filtering
    while maintaining flexibility for dynamic workflows. It automatically includes:
    - Base workflow fields (iteration_count, goal, etc.)
    - All declared node outputs (including those with periods like 'summary_md')
    - Metadata fields for each node
    
    Uses programmatic TypedDict creation for proper type handling without exec complexity.
    """
    fields: dict[str, Any] = {}
    
    # Base workflow fields that should always be present
    fields["iteration_count"] = int
    fields["goal"] = str
    fields["workflow_context"] = str
    fields["user_request"] = str
    fields["workflow_config"] = Dict[str, Any]
    # HITL refinement accumulation
    fields["refinement_notes"] = Any
    fields["refinement_history"] = List[Any]
    
    # Scratch namespace - each node writes to its own key (reducing channel to handle parallel writes)
    fields["scratch"] = Annotated[Dict[str, Any], dict_merge]
    
    # LangGraph-native message handling with proper reducer
    fields["messages"] = Annotated[List[Any], add_messages]
    
    # Workflow control fields
    fields["workflow_name"] = str
    fields["thread_id"] = str
    
    # Collect all node outputs and inputs
    for node in config.iter_nodes():
        # Add declared outputs
        outputs = node.outputs or []
        for output in outputs:
            if output not in fields:
                fields[output] = Any
        
        # Add declared inputs
        inputs = node.inputs or []
        for input_key in inputs:
            if input_key not in fields:
                fields[input_key] = Any
        
        # Add metadata field for this node
        metadata_key = f"{node.name}_metadata"
        fields[metadata_key] = Dict[str, Any]
    
    # Create a class that behaves like a dictionary but has type annotations
    # This satisfies LangGraph's requirement for both schema and dict-like behavior
    class DynamicWorkflowState(dict):
        __annotations__ = fields
        
        def __init__(self, **kwargs):
            # Initialize as a dictionary and accept any keyword arguments
            super().__init__()
            self.update(kwargs)
    
    return DynamicWorkflowState


# Keep the old function name for backward compatibility
def build_simple_workflow_schema(config: WorkflowConfig):
    """
    Alias for build_dynamic_workflow_state_schema to maintain backward compatibility.
    """
    return build_dynamic_workflow_state_schema(config) 