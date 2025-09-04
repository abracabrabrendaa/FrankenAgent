#!/usr/bin/env python3
"""
Task Tool Plugin - Enhanced for LangGraph 0.6+ Best Practices

This plugin executes builder-compiled tasks directly with explicit input/output mapping.
It is NOT a LangGraph ToolNode that consumes AIMessage.tool_calls.

Key Enhancements:
- PATCH A: Allowlist-only input approach (no more full state leakage)
- PATCH B: Fixed timeout enforcement bug (timeout now actually applied)
- PATCH C: Optional schema validation for explicit, typed inputs
- PATCH D: Renamed to TaskToolPlugin with clear documentation
- Output discipline: Enforces declared outputs only via allowlist

For LLM-driven tool-calling workflows, use the prebuilt ToolNode from langgraph.prebuilt.
"""

import asyncio
from typing import Dict, Any, Callable
from pydantic import BaseModel, ValidationError
from core.workflows.main.utils.workflow_config import WorkflowNode
from core.frameworks.langgraph.node_types.base.node_type_registry import NodeTypePlugin
from core.frameworks.langgraph.node_types.base.mixins.universal_utilities_mixin_2 import UniversalUtilitiesMixin2
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import get_workflow_task_registry

from core.tools.logging.core.manager import get_logger
from core.tools.logging.core.decorators import log_node_events_async
from core.tools.logging.core.manager import get_logger
from dotenv import load_dotenv

logger = get_logger()
load_dotenv()


async def with_timeout(fn, seconds=60):
    """Execute function with timeout protection"""
    # Handle both coroutines and functions that return coroutines
    if asyncio.iscoroutine(fn):
        return await asyncio.wait_for(fn, timeout=seconds)
    elif asyncio.iscoroutinefunction(fn):
        return await asyncio.wait_for(fn(), timeout=seconds)
    else:
        # Try to call it as a regular function
        result = fn()
        if asyncio.iscoroutine(result):
            return await asyncio.wait_for(result, timeout=seconds)
        else:
            return result


async def with_retry(fn, attempts=2, backoff=0.5):
    """Execute function with retry logic for transient errors"""
    for i in range(attempts):
        try:
            # Handle both coroutines and functions that return coroutines
            if asyncio.iscoroutine(fn):
                return await fn
            elif asyncio.iscoroutinefunction(fn):
                return await fn()
            else:
                # Try to call it as a regular function
                result = fn()
                if asyncio.iscoroutine(result):
                    return await result
                else:
                    return result
        except Exception as e:
            # Check if this is a transient error that should be retried
            if i == attempts - 1:  # Last attempt
                raise  # Re-raise the final error
            
            # Check if error is transient (network, timeout, etc.)
            if any(keyword in str(e).lower() for keyword in ["timeout", "network", "connection", "rate limit", "temporary"]):
                get_logger().emit("debug", message=f"Retrying due to transient error: {e}", category="tool_node", attempt=i+1)
                await asyncio.sleep(backoff * (2 ** i))  # Exponential backoff
                continue
            else:
                # Non-transient error, don't retry
                raise
    
    # This should never be reached, but just in case
    raise RuntimeError("Retry loop completed without returning or raising")


class TaskToolPlugin(NodeTypePlugin, UniversalUtilitiesMixin2):
    """
    Task Tool Plugin - Executes builder-compiled tasks
    
    This is NOT a LangGraph ToolNode that consumes AIMessage.tool_calls.
    This plugin executes builder-compiled tasks directly with explicit input/output mapping.
    
    For LLM-driven tool-calling workflows, use the prebuilt ToolNode from langgraph.prebuilt
    and keep this plugin for non-LLM task execution.
    """
    
    @property
    def name(self) -> str:
        return "task"
    
    def _validate_task_inputs(self, task_name: str, inputs: Dict[str, Any], task_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        PATCH C: Validate tool inputs against schema if provided
        
        This aligns with "narrow tools, clear signatures" best practices.
        Tools can optionally provide a schema for input validation.
        """
        # Check if tool provides a schema for validation
        schema_class = task_config.get("input_schema")
        if schema_class and isinstance(schema_class, type) and issubclass(schema_class, BaseModel):
            try:
                # Validate inputs against schema
                validated_inputs = schema_class(**inputs)
                return validated_inputs.dict()
            except ValidationError as e:
                logger.emit("error", 
                    message=f"Input validation failed for tool {task_name}: {e}",
                    category="task_tool_plugin",
                    task_name=task_name,
                    validation_errors=str(e)
                )
                raise ValueError(f"Input validation failed for tool {task_name}: {e}")
        
        # No schema provided, return inputs as-is
        return inputs

    def _adapt_inputs_for_task(self, state: Dict[str, Any], node_config: WorkflowNode, task_config: Dict[str, Any]) -> Dict[str, Any]:
        """Adapt workflow state inputs to tool-specific input format using allowlist approach"""
        adapted_inputs = {}
        
        # Get declared inputs from node config
        declared_inputs = node_config.inputs or []
        
        # Apply input field mapping (if configured)
        input_mapping = task_config.get('input_mapping', {})
        
        # PATCH A: Use allowlist approach - only include explicitly allowed inputs
        # Start with declared inputs
        allowed = set(declared_inputs)
        
        # Add mapped inputs from input_mapping
        allowed.update(input_mapping.values())
        
        # Only include state keys that are explicitly allowed
        for key in allowed:
            if key in state:
                adapted_inputs[key] = state[key]
        
        # Apply input field mapping (if configured)
        if input_mapping:
            for tool_input, workflow_input in input_mapping.items():
                if workflow_input in adapted_inputs:
                    adapted_inputs[tool_input] = adapted_inputs[workflow_input]
        
        # Optional: allow pass-through extras explicitly via config
        pass_through_keys = task_config.get("pass_through", [])
        for key in pass_through_keys:
            if key in state:
                adapted_inputs[key] = state[key]
        
        # 🆕 PRIORITIZE EFFECTS PAYLOAD: Effects payload takes precedence over config fields
        # This fixes the issue where effects payload was being overwritten by node config
        # BUT only for keys that are in our allowlist (declared inputs, mapped inputs, or pass_through)
        # Transitional compatibility toggle: strict_inputs controls full state inclusion
        include_state = not bool(task_config.get("strict_inputs", True))
        effects_allowed = allowed | set(pass_through_keys)
        
        for key, value in state.items():
            # Skip reserved state keys that shouldn't be passed to tools
            if key not in ["_workflow_config", "thread_id", "__current_node__"]:
                # Only include if it's in our allowlist (effects precedence within allowlist)
                if key in effects_allowed:
                    adapted_inputs[key] = value
        
        # 🆕 MERGE CONFIG FIELDS: Add relevant config fields to tool input (only if not already set by effects)
        # This ensures config fields are used as fallbacks, not overrides
        for key, value in task_config.items():
            # Skip reserved config fields that shouldn't be passed to tools
            if key not in ["operation", "node_name", "wrapped_config", "input_mapping", "output_mapping", "tool_name", "pass_through", "strict_inputs", "timeout", "retry_attempts"]:
                # Only set config field if effects payload didn't already set it
                if key not in adapted_inputs:
                    adapted_inputs[key] = value
        
        # Universal input structure - ALL tools receive wrapped inputs
        task_name = getattr(node_config, 'task', '')
        
        # Wrap inputs in a standard structure for ALL tools
        wrapped = {
            "inputs": adapted_inputs,
            "node_name": task_config.get("node_name", task_name),
            "wrapped_config": task_config.get("wrapped_config", {})
        }
        
        # Transitional compatibility: include full state only if strict_inputs is false
        if include_state:
            # TEMPORARY for legacy tools; remove after migration
            wrapped["state"] = state
        
        return wrapped

    def create_node_function(self, node_config: WorkflowNode) -> Callable:
        """Create a tool node function that compiles tools to functions using builder pattern only"""
        @log_node_events_async(node_config.name)
        async def task_function(state: Dict[str, Any], config=None, runtime=None) -> Dict[str, Any]:
            task_name = getattr(node_config, 'task', None)
            if not task_name:
                raise ValueError(f"Task name is required for node {node_config.name}")
            
            task_config = getattr(node_config, 'config', None) or {}
            task_config["task_name"] = task_name
            
            # Always use the adapter so builders get the uniform shape
            adapted = self._adapt_inputs_for_task(state, node_config, task_config)
            
            # Add thread_id for tools that need it (both wrapped and mirrored for legacy tools)
            thread_id = getattr(runtime, "thread_id", None) or state.get("thread_id")
            adapted["inputs"]["thread_id"] = thread_id
            if thread_id is not None:
                adapted["thread_id"] = thread_id
            
            # NEW: Resolve artifact references in tool inputs before execution
            resolved_inputs = self.resolve_task_inputs(node_config, adapted["inputs"], state)
            adapted["inputs"] = resolved_inputs
            
            # PATCH C: Validate inputs against schema if provided
            validated_inputs = self._validate_task_inputs(task_name, adapted["inputs"], task_config)
            adapted["inputs"] = validated_inputs
            
            # Compile task to function using builder pattern
            registry = get_workflow_task_registry()
            task_fn = registry.compile(task_name, config=task_config)
            
            # PATCH B: Actually enforce timeout + retry
            timeout_s = int(task_config.get("timeout", 60))  # Default 60 seconds
            retry_attempts = int(task_config.get("retry_attempts", 2))  # Default 2 attempts
            
            async def execute_task():
                return await task_fn(adapted)
            
            # Wrap timeout inside retry so each attempt is bounded
            async def bounded_execute():
                return await with_timeout(execute_task, timeout_s)
            
            # Execute with retry, where each attempt is bounded by timeout
            result = await with_retry(
                bounded_execute,  # Pass the bounded execution function
                attempts=retry_attempts
            )
            
            # Apply universal utilities (includes I/O mapping, debug logging, postprocess)
            updates = self.apply_universal_utilities(node_config, result, state)
            
            return updates
            
        return task_function