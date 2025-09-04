"""
Function tool wrapper for agent tools.
Adapted from AutoGen's FunctionTool class for our system.
"""

import asyncio
import functools
from typing import Any, Callable, Dict, Optional, Type

from pydantic import BaseModel

from core.tools.autogen_wrappers.schema_utils import get_function_schema, args_base_model_from_signature, get_typed_signature


class AutoGenFunctionWrapper:
    """
    Create custom tools by wrapping standard Python functions.
    
    Adapted from AutoGen's FunctionTool for our agent system.
    
    Args:
        func: The function to wrap and expose as a tool
        description: A description to inform the model of the function's purpose
        name: An optional custom name for the tool (defaults to function name)
        strict: If True, the tool schema will only contain explicitly defined arguments
    """
    
    def __init__(
        self,
        func: Callable[..., Any],
        description: str,
        name: Optional[str] = None,
        strict: bool = False,
    ) -> None:
        self._func = func
        self._signature = get_typed_signature(func)
        func_name = name or func.func.__name__ if isinstance(func, functools.partial) else name or func.__name__
        self._args_model = args_base_model_from_signature(func_name + "args", self._signature)
        self._has_cancellation_support = "cancellation_token" in self._signature.parameters
        self._return_type = self._signature.return_annotation
        self._name = func_name
        self._description = description
        self._strict = strict
        
        # Generate the schema
        self._schema = get_function_schema(func, name=func_name, description=description)
    
    @property
    def name(self) -> str:
        """Get the tool name."""
        return self._name
    
    @property
    def description(self) -> str:
        """Get the tool description."""
        return self._description
    
    @property
    def schema(self) -> Dict[str, Any]:
        """Get the OpenAI-compatible schema for this tool."""
        return self._schema
    
    def args_type(self) -> Type[BaseModel]:
        """Get the Pydantic model for the arguments."""
        return self._args_model
    
    def return_type(self) -> Any:
        """Get the return type annotation."""
        return self._return_type
    
    async def execute(self, inputs: Dict[str, Any]) -> Any:
        """
        Execute the wrapped function with the provided inputs.
        
        Args:
            inputs: Dictionary of input parameters
            
        Returns:
            The result of the function execution
        """
        # Validate inputs using the Pydantic model
        validated_args = self._args_model.model_validate(inputs)
        
        # Convert to kwargs for function call
        kwargs = {}
        for name in self._signature.parameters.keys():
            if hasattr(validated_args, name):
                kwargs[name] = getattr(validated_args, name)
        
        # Execute the function
        if asyncio.iscoroutinefunction(self._func):
            if self._has_cancellation_support:
                # TODO: Add cancellation token support if needed
                result = await self._func(**kwargs)
            else:
                result = await self._func(**kwargs)
        else:
            if self._has_cancellation_support:
                # TODO: Add cancellation token support if needed
                result = await asyncio.get_event_loop().run_in_executor(
                    None, functools.partial(self._func, **kwargs)
                )
            else:
                result = await asyncio.get_event_loop().run_in_executor(
                    None, functools.partial(self._func, **kwargs)
                )
        
        return result
    
    def return_value_as_string(self, value: Any) -> str:
        """Convert the return value to a string representation."""
        if isinstance(value, BaseModel):
            dumped = value.model_dump()
            if isinstance(dumped, dict):
                import json
                return json.dumps(dumped)
            return str(dumped)
        return str(value)
    
    def __repr__(self) -> str:
        return f"AutoGenFunctionWrapper(name='{self._name}', description='{self._description}')" 