"""
Decorators for easy tool creation and registration.
"""

import functools
from typing import Any, Callable,  Optional

from core.tools.autogen_wrappers.function_wrapper import AutoGenFunctionWrapper


def tool(
    description: str,
    name: Optional[str] = None,
    strict: bool = False,
    register: bool = True
):
    """
    Decorator to convert a function into an agent tool.
    
    Args:
        description: Description of what the tool does
        name: Optional custom name for the tool (defaults to function name)
        strict: If True, only explicitly defined arguments are allowed
        register: If True, automatically register with the tool registry
        
    Example:
        @tool(description="Get weather information for a city")
        def get_weather(city: str, country: str = "US") -> str:
            return f"Weather in {city}, {country}: Sunny"
            
        # The function is now wrapped as a tool
        result = await get_weather.execute({"city": "New York"})
    """
    def decorator(func: Callable[..., Any]) -> AutoGenFunctionWrapper:
        # Create the wrapper
        wrapper = AutoGenFunctionWrapper(
            func=func,
            description=description,
            name=name,
            strict=strict
        )
        
        # Add the wrapper as an attribute to the original function
        # This allows both the original function and the tool to be accessible
        func.tool = wrapper
        
        # Add execute method to the function for convenience
        func.execute = wrapper.execute
        func.schema = wrapper.schema
        func.name = wrapper.name
        func.description = wrapper.description
        
        # Register with tool registry if requested
        if register:
            try:
                from core.tools.node_types.tool_nodes.workflow_tool_registry import WorkflowToolRegistry
                registry = WorkflowToolRegistry()
                registry.register_tool(wrapper.name, wrapper)
            except ImportError:
                # Registry not available, skip registration
                pass
        
        return wrapper
    
    return decorator


def async_tool(
    description: str,
    name: Optional[str] = None,
    strict: bool = False,
    register: bool = True
):
    """
    Decorator for async functions to convert them into agent tools.
    
    Args:
        description: Description of what the tool does
        name: Optional custom name for the tool (defaults to function name)
        strict: If True, only explicitly defined arguments are allowed
        register: If True, automatically register with the tool registry
        
    Example:
        @async_tool(description="Fetch data from API")
        async def fetch_data(url: str, timeout: int = 30) -> Dict[str, Any]:
            # Async implementation
            return {"data": "fetched"}
    """
    def decorator(func: Callable[..., Any]) -> AutoGenFunctionWrapper:
        # Create the wrapper
        wrapper = AutoGenFunctionWrapper(
            func=func,
            description=description,
            name=name,
            strict=strict
        )
        
        # Add the wrapper as an attribute to the original function
        func.tool = wrapper
        
        # Add execute method to the function for convenience
        func.execute = wrapper.execute
        func.schema = wrapper.schema
        func.name = wrapper.name
        func.description = wrapper.description
        
        # Register with tool registry if requested
        if register:
            try:
                from core.tools.node_types.tool_nodes.workflow_tool_registry import WorkflowToolRegistry
                registry = WorkflowToolRegistry()
                registry.register_tool(wrapper.name, wrapper)
            except ImportError:
                # Registry not available, skip registration
                pass
        
        return wrapper
    
    return decorator


def register_tool(
    func: Callable[..., Any],
    description: str,
    name: Optional[str] = None,
    strict: bool = False
) -> AutoGenFunctionWrapper:
    """
    Register a function as a tool without using a decorator.
    
    Args:
        func: The function to register as a tool
        description: Description of what the tool does
        name: Optional custom name for the tool (defaults to function name)
        strict: If True, only explicitly defined arguments are allowed
        
    Returns:
        The AutoGenFunctionWrapper instance
        
    Example:
        def calculate_sum(a: int, b: int) -> int:
            return a + b
            
        sum_tool = register_tool(
            calculate_sum,
            description="Add two numbers together"
        )
    """
    wrapper = AutoGenFunctionWrapper(
        func=func,
        description=description,
        name=name,
        strict=strict
    )
    
    # Register with tool registry
    try:
        from core.tools.node_types.tool_nodes.workflow_tool_registry import WorkflowToolRegistry
        registry = WorkflowToolRegistry()
        registry.register_tool(wrapper.name, wrapper)
    except ImportError:
        # Registry not available, skip registration
        pass
    
    return wrapper 