"""
Enhanced Decorators for unified logging system

Provides automatic event capture for common patterns.
Reduces manual event emission by 80% through decorators.
"""

import functools
import time
from typing import Dict, Any, Callable
from core.tools.logging.core.manager import get_logger

def log_node_events(node_name: str):
    """Decorator for LangGraph nodes that auto-emits span_start/span_end"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(state: Dict[str, Any], config=None, runtime=None) -> Dict[str, Any]:
            # Extract agent info from state
            agent_name = state.get('agent_name') or state.get('current_agent')
            
            # Auto-emit span_start (not node_start to avoid duplication)
            logger = get_logger()
            logger.emit("span_start", span_name="node", component=func.__name__, node_name=node_name, agent_name=agent_name)
            
            start_time = time.time()
            try:
                # Call function with appropriate signature for LangGraph 0.6+
                if config is None:
                    result = func(state)
                else:
                    result = func(state, config, runtime)
                
                # Auto-emit span_end with success
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("span_end", 
                           span_name="node",
                           component=func.__name__,
                           node_name=node_name, 
                           agent_name=agent_name,
                           success=True,
                           duration_ms=duration_ms,
                           result=result)
                return result
            except Exception as e:
                # Auto-emit span_end with error
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("span_end",
                           span_name="node",
                           component=func.__name__,
                           node_name=node_name,
                           agent_name=agent_name, 
                           success=False,
                           error=str(e),
                           duration_ms=duration_ms)
                raise
        return wrapper
    return decorator

def log_node_events_async(node_name: str):
    """Decorator for async LangGraph nodes that auto-emits span_start/span_end"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(state: Dict[str, Any], config=None, runtime=None) -> Dict[str, Any]:
            # Extract agent info from state
            agent_name = state.get('agent_name') or state.get('current_agent')
            
            # Auto-emit span_start (not node_start to avoid duplication)
            logger = get_logger()
            logger.emit("span_start", span_name="node", component=func.__name__, node_name=node_name, agent_name=agent_name)
            
            start_time = time.time()
            try:
                # Call function with appropriate signature for LangGraph 0.6+
                if config is None:
                    result = await func(state)
                else:
                    result = await func(state, config, runtime)
                
                # Auto-emit span_end with success
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("span_end", 
                           span_name="node",
                           component=func.__name__,
                           node_name=node_name, 
                           agent_name=agent_name,
                           success=True,
                           duration_ms=duration_ms,
                           result=result)
                return result
            except Exception as e:
                # Auto-emit span_end with error
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("span_end",
                           span_name="node",
                           component=func.__name__,
                           node_name=node_name,
                           agent_name=agent_name, 
                           success=False,
                           error=str(e),
                           duration_ms=duration_ms)
                raise
        return wrapper
    return decorator

def log_tool_use(tool_name: str):
    """Decorator for tool execution that captures usage metrics"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            
            # Auto-emit tool_start
            logger = get_logger()
            logger.emit("tool_start", tool_name=tool_name)
            
            try:
                result = func(*args, **kwargs)
                
                # Auto-emit tool_end with success
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("tool_end",
                           tool_name=tool_name,
                           success=True,
                           duration_ms=duration_ms,
                           result=result)
                return result
            except Exception as e:
                # Auto-emit tool_end with error
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("tool_end",
                           tool_name=tool_name,
                           success=False,
                           error=str(e),
                           duration_ms=duration_ms)
                raise
        return wrapper
    return decorator

def log_tool_use_async(tool_name: str):
    """Decorator for async tool execution that captures usage metrics"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            
            # Auto-emit tool_start
            logger = get_logger()
            logger.emit("tool_start", tool_name=tool_name)
            
            try:
                result = await func(*args, **kwargs)
                
                # Auto-emit tool_end with success
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("tool_end",
                           tool_name=tool_name,
                           success=True,
                           duration_ms=duration_ms,
                           result=result)
                return result
            except Exception as e:
                # Auto-emit tool_end with error
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("tool_end",
                           tool_name=tool_name,
                           success=False,
                           error=str(e),
                           duration_ms=duration_ms)
                raise
        return wrapper
    return decorator

def log_workflow_events(workflow_name: str):
    """Decorator for workflow execution that captures workflow lifecycle"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            
            # Auto-emit workflow_start
            logger = get_logger()
            logger.emit("workflow_start", 
                       workflow_name=workflow_name,
                       goal=kwargs.get('goal'))
            
            try:
                result = func(*args, **kwargs)
                
                # Auto-emit workflow_end with success
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("workflow_end",
                           workflow_name=workflow_name,
                           success=True,
                           duration_ms=duration_ms,
                           final_state=result)
                return result
            except Exception as e:
                # Auto-emit workflow_end with error
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("workflow_end",
                           workflow_name=workflow_name,
                           success=False,
                           error=str(e),
                           duration_ms=duration_ms)
                raise
        return wrapper
    return decorator

def log_workflow_events_async(workflow_name: str):
    """Decorator for async workflow execution that captures workflow lifecycle"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            
            # Auto-emit workflow_start
            logger = get_logger()
            logger.emit("workflow_start", 
                       workflow_name=workflow_name,
                       goal=kwargs.get('goal'))
            
            try:
                result = await func(*args, **kwargs)
                
                # Auto-emit workflow_end with success
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("workflow_end",
                           workflow_name=workflow_name,
                           success=True,
                           duration_ms=duration_ms,
                           final_state=result)
                return result
            except Exception as e:
                # Auto-emit workflow_end with error
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("workflow_end",
                           workflow_name=workflow_name,
                           success=False,
                           error=str(e),
                           duration_ms=duration_ms)
                raise
        return wrapper
    return decorator

def log_span(span_name: str, component: str):
    """Decorator for instrumentation spans that captures component lifecycle"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            
            # Auto-emit span_start
            logger = get_logger()
            logger.emit("span_start", 
                       span_name=span_name,
                       component=component)
            
            try:
                result = func(*args, **kwargs)
                
                # Auto-emit span_end with success
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("span_end",
                           span_name=span_name,
                           component=component,
                           success=True,
                           duration_ms=duration_ms)
                return result
            except Exception as e:
                # Auto-emit span_end with error
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("span_end",
                           span_name=span_name,
                           component=component,
                           success=False,
                           error=str(e),
                           duration_ms=duration_ms)
                raise
        return wrapper
    return decorator

def log_span_async(span_name: str, component: str):
    """Decorator for async instrumentation spans that captures component lifecycle"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            
            # Auto-emit span_start
            logger = get_logger()
            logger.emit("span_start", 
                       span_name=span_name,
                       component=component)
            
            try:
                result = await func(*args, **kwargs)
                
                # Auto-emit span_end with success
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("span_end",
                           span_name=span_name,
                           component=component,
                           success=True,
                           duration_ms=duration_ms)
                return result
            except Exception as e:
                # Auto-emit span_end with error
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("span_end",
                           span_name=span_name,
                           component=component,
                           success=False,
                           error=str(e),
                           duration_ms=duration_ms)
                raise
        return wrapper
    return decorator

def log_agent_events(agent_name: str):
    """Decorator for agent execution that captures agent lifecycle"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            task = kwargs.get('task', 'Unknown task')
            model = kwargs.get('model', 'Unknown model')
            
            # Auto-emit agent_start
            logger = get_logger()
            logger.emit("agent_start", 
                       agent_name=agent_name,
                       task=task,
                       model=model)
            
            try:
                result = func(*args, **kwargs)
                
                # Auto-emit agent_end with success
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("agent_end",
                           agent_name=agent_name,
                           success=True,
                           duration_ms=duration_ms,
                           result=result)
                
                # Also emit agent_run event for token tracking
                logger.emit("agent_run",
                           agent_name=agent_name,
                           tokens_prompt=result.get("tokens_prompt", 0),
                           tokens_completion=result.get("tokens_completion", 0),
                           cost_estimate=result.get("cost_estimate", 0.0),
                           model=result.get("model", model),
                           success=True,
                           task=task,
                           output_preview=result.get("output_preview"),
                           duration_ms=duration_ms,
                           error=result.get("error"))
                return result
            except Exception as e:
                # Auto-emit agent_end with error
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("agent_end",
                           agent_name=agent_name,
                           success=False,
                           error=str(e),
                           duration_ms=duration_ms)
                raise
        return wrapper
    return decorator

def log_agent_events_async(agent_name: str):
    """Decorator for async agent execution that captures agent lifecycle"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            task = kwargs.get('task', 'Unknown task')
            model = kwargs.get('model', 'Unknown model')
            
            # Auto-emit agent_start
            logger = get_logger()
            logger.emit("agent_start", 
                       agent_name=agent_name,
                       task=task,
                       model=model)
            
            try:
                result = await func(*args, **kwargs)
                
                # Auto-emit agent_end with success
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("agent_end",
                           agent_name=agent_name,
                           success=True,
                           duration_ms=duration_ms,
                           result=result)
                
                # Also emit agent_run event for token tracking
                logger.emit("agent_run",
                           agent_name=agent_name,
                           tokens_prompt=result.get("tokens_prompt", 0),
                           tokens_completion=result.get("tokens_completion", 0),
                           cost_estimate=result.get("cost_estimate", 0.0),
                           model=result.get("model", model),
                           success=True,
                           task=task,
                           output_preview=result.get("output_preview"),
                           duration_ms=duration_ms,
                           error=result.get("error"))
                return result
            except Exception as e:
                # Auto-emit agent_end with error
                duration_ms = int((time.time() - start_time) * 1000)
                logger.emit("agent_end",
                           agent_name=agent_name,
                           success=False,
                           error=str(e),
                           duration_ms=duration_ms)
                raise
        return wrapper
    return decorator 