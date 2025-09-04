"""
Telemetry Wrapper for Agent Execution

Provides distributed tracing and metrics collection for agent operations
with minimal disruption to existing agent code.
"""

import time
import functools
import asyncio
from typing import Callable
from opentelemetry import trace, metrics
from opentelemetry.trace import Status, StatusCode

# Always define get_tracer and get_meter for linter/runtime safety
try:
    # Use OpenTelemetry's built-in functions directly
    def get_tracer() -> trace.Tracer:
        return trace.get_tracer("agno-mvp")
    def get_meter() -> metrics.Meter:
        return metrics.get_meter("agno-mvp")
    TELEMETRY_AVAILABLE = True
except ImportError:
    TELEMETRY_AVAILABLE = False
    def get_tracer() -> trace.Tracer:
        return trace.get_tracer("agno-mvp-noop")
    def get_meter() -> metrics.Meter:
        return metrics.get_meter("agno-mvp-noop")

def with_telemetry(agent_name: str, operation: str = "execute"):
    """
    Decorator to add telemetry to agent operations.
    
    Args:
        agent_name: Name of the agent for identification
        operation: Type of operation being performed
    
    Returns:
        Decorated function with telemetry
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            if not TELEMETRY_AVAILABLE:
                return await func(*args, **kwargs)
            tracer = get_tracer()
            meter = get_meter()
            execution_time = meter.create_histogram(
                name=f"{agent_name}_{operation}_duration_seconds",
                description=f"Duration of {operation} for {agent_name}",
                unit="s"
            )
            success_counter = meter.create_counter(
                name=f"{agent_name}_{operation}_success_total",
                description=f"Successful {operation} operations for {agent_name}"
            )
            error_counter = meter.create_counter(
                name=f"{agent_name}_{operation}_error_total",
                description=f"Failed {operation} operations for {agent_name}"
            )
            with tracer.start_as_current_span(f"agent.{agent_name}.{operation}") as span:
                start_time = time.time()
                span.set_attribute("agent.name", agent_name)
                span.set_attribute("operation.type", operation)
                if args and hasattr(args[0], 'name'):
                    span.set_attribute("agent.instance", args[0].name)
                try:
                    result = await func(*args, **kwargs)
                    duration = time.time() - start_time
                    execution_time.record(duration)
                    success_counter.add(1)
                    if isinstance(result, dict):
                        span.set_attribute("result.success", True)
                        if "tokens_prompt" in result:
                            span.set_attribute("result.tokens_prompt", result["tokens_prompt"])
                        if "tokens_completion" in result:
                            span.set_attribute("result.tokens_completion", result["tokens_completion"])
                        if "cost_estimate" in result:
                            span.set_attribute("result.cost_estimate", result["cost_estimate"])
                    span.set_status(Status(StatusCode.OK))
                    return result
                except Exception as e:
                    duration = time.time() - start_time
                    execution_time.record(duration)
                    error_counter.add(1)
                    span.set_attribute("error.type", type(e).__name__)
                    span.set_attribute("error.message", str(e))
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    span.record_exception(e)
                    raise
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            if not TELEMETRY_AVAILABLE:
                return func(*args, **kwargs)
            tracer = get_tracer()
            meter = get_meter()
            execution_time = meter.create_histogram(
                name=f"{agent_name}_{operation}_duration_seconds",
                description=f"Duration of {operation} for {agent_name}",
                unit="s"
            )
            success_counter = meter.create_counter(
                name=f"{agent_name}_{operation}_success_total",
                description=f"Successful {operation} operations for {agent_name}"
            )
            error_counter = meter.create_counter(
                name=f"{agent_name}_{operation}_error_total",
                description=f"Failed {operation} operations for {agent_name}"
            )
            with tracer.start_as_current_span(f"agent.{agent_name}.{operation}") as span:
                start_time = time.time()
                span.set_attribute("agent.name", agent_name)
                span.set_attribute("operation.type", operation)
                if args and hasattr(args[0], 'name'):
                    span.set_attribute("agent.instance", args[0].name)
                try:
                    result = func(*args, **kwargs)
                    duration = time.time() - start_time
                    execution_time.record(duration)
                    success_counter.add(1)
                    if isinstance(result, dict):
                        span.set_attribute("result.success", True)
                        if "tokens_prompt" in result:
                            span.set_attribute("result.tokens_prompt", result["tokens_prompt"])
                        if "tokens_completion" in result:
                            span.set_attribute("result.tokens_completion", result["tokens_completion"])
                        if "cost_estimate" in result:
                            span.set_attribute("result.cost_estimate", result["cost_estimate"])
                    span.set_status(Status(StatusCode.OK))
                    return result
                except Exception as e:
                    duration = time.time() - start_time
                    execution_time.record(duration)
                    error_counter.add(1)
                    span.set_attribute("error.type", type(e).__name__)
                    span.set_attribute("error.message", str(e))
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    span.record_exception(e)
                    raise
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    return decorator

def trace_workflow_node(node_name: str, operation: str = "execute"):
    """
    Decorator to add telemetry to workflow node operations.
    
    Args:
        node_name: Name of the workflow node
        operation: Type of operation being performed
    
    Returns:
        Decorated function with telemetry
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            if not TELEMETRY_AVAILABLE:
                return await func(*args, **kwargs)
            tracer = get_tracer()
            meter = get_meter()
            execution_time = meter.create_histogram(
                name=f"workflow_node_{node_name}_{operation}_duration_seconds",
                description=f"Duration of {operation} for workflow node {node_name}",
                unit="s"
            )
            success_counter = meter.create_counter(
                name=f"workflow_node_{node_name}_{operation}_success_total",
                description=f"Successful {operation} operations for workflow node {node_name}"
            )
            error_counter = meter.create_counter(
                name=f"workflow_node_{node_name}_{operation}_error_total",
                description=f"Failed {operation} operations for workflow node {node_name}"
            )
            with tracer.start_as_current_span(f"workflow.node.{node_name}.{operation}") as span:
                start_time = time.time()
                span.set_attribute("workflow.node.name", node_name)
                span.set_attribute("operation.type", operation)
                if args and isinstance(args[0], dict):
                    state = args[0]
                    if "workflow_id" in state:
                        span.set_attribute("workflow.id", state["workflow_id"])
                    if "node_name" in state:
                        span.set_attribute("workflow.node.current", state["node_name"])
                try:
                    result = await func(*args, **kwargs)
                    duration = time.time() - start_time
                    execution_time.record(duration)
                    success_counter.add(1)
                    span.set_status(Status(StatusCode.OK))
                    return result
                except Exception as e:
                    duration = time.time() - start_time
                    execution_time.record(duration)
                    error_counter.add(1)
                    span.set_attribute("error.type", type(e).__name__)
                    span.set_attribute("error.message", str(e))
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    span.record_exception(e)
                    raise
        return async_wrapper
    return decorator