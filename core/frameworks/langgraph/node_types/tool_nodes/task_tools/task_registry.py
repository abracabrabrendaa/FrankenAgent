#!/usr/bin/env python3
"""
Workflow Tool Registry
Builder-only tool system with no legacy instance support
Enhanced with dynamic tool loading capabilities
"""

from typing import Dict, Callable, Awaitable, Iterable

ToolCallable = Callable[[dict], Awaitable[dict]]
ToolBuilder = Callable[[dict], ToolCallable]  # builder(config) -> async tool(ctx)

class WorkflowTaskRegistry:
    """Registry for workflow-executable tools using builder pattern only"""
    
    def __init__(self, loader=None):
        self._builders: Dict[str, ToolBuilder] = {}
        # Lazy import to avoid circular dependencies
        self._loader = loader

    def register(self, name: str, builder: ToolBuilder) -> None:
        """Register a tool builder function"""
        if name in self._builders:
            raise ValueError(f"Tool '{name}' already registered")
        self._builders[name] = builder

    def compile(self, name: str, config: dict) -> ToolCallable:
        """Compile a tool to a callable using its builder"""
        # Try to get the tool from registry first
        if name in self._builders:
            return self._builders[name](config)
        
        # If not found, try to load it dynamically
        if self._loader:
            try:
                self._loader.ensure_tasks_registered([name])
                # Try again after loading
                if name in self._builders:
                    return self._builders[name](config)
            except Exception as e:
                raise ValueError(f"Tool '{name}' not found and could not be loaded: {e}")
        
        raise ValueError(f"Tool '{name}' not registered")

    def get_all_tools(self) -> list[str]:
        """Get all registered tool names"""
        return list(self._builders.keys())
    
    def ensure_tasks_registered(self, task_names: Iterable[str]) -> None:
        """Ensure that the specified tasks are registered using the loader."""
        if self._loader:
            self._loader.ensure_tasks_registered(task_names)
        else:
            # Fallback to manual loading if no loader is available
            from .dynamic_task_loader import get_dynamic_task_loader
            loader = get_dynamic_task_loader()
            loader.ensure_tasks_registered(task_names)
    
    def load_all_tasks(self) -> None:
        """Load all available tasks using the loader."""
        if self._loader:
            self._loader.load_all_tasks()
        else:
            # Fallback to manual loading if no loader is available
            from .dynamic_task_loader import get_dynamic_task_loader
            loader = get_dynamic_task_loader()
            loader.load_all_tasks()
    
    # Backward compatibility aliases
    def ensure_tools_registered(self, tool_names: Iterable[str]) -> None:
        """Backward compatibility alias for ensure_tasks_registered."""
        self.ensure_tasks_registered(tool_names)
    
    def load_all_tools(self) -> None:
        """Backward compatibility alias for load_all_tasks."""
        self.load_all_tasks()

# Global workflow tool registry with dynamic loader
def _create_registry_with_loader() -> WorkflowTaskRegistry:
    """Create registry with dynamic loader to avoid circular imports."""
    from .dynamic_task_loader import get_dynamic_task_loader
    loader = get_dynamic_task_loader()
    return WorkflowTaskRegistry(loader=loader)

_registry = _create_registry_with_loader()

def get_workflow_task_registry() -> WorkflowTaskRegistry:
    """Get the global workflow tool registry"""
    return _registry

def register_workflow_task_builder(tool_name: str, builder: ToolBuilder):
    """Register a tool builder function in the global registry"""
    _registry.register(tool_name, builder) 