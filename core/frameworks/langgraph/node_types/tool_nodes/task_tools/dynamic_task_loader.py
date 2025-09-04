#!/usr/bin/env python3
"""
Dynamic Task Loader - Convention-based task discovery
Replaces hardcoded TOOL_MODULES with automatic discovery of tasks (not tools)
"""

import os
import importlib
import inspect
from typing import Dict, List, Iterable, Optional, Callable, Any
from pathlib import Path

# Lazy import to avoid circular dependencies

class DynamicTaskLoader:
    """
    Dynamic task loader that discovers tasks by convention.
    
    Convention:
    - Files matching *_tool.py pattern (these are actually tasks, not tools)
    - Functions matching build_* pattern
    - Module-level registration with get_workflow_task_registry()
    
    Lazy instantiation: Only discovers and loads tasks when requested via config.
    """
    
    def __init__(self, base_paths: Optional[List[str]] = None):
        """
        Initialize the dynamic loader with lazy discovery.
        
        Args:
            base_paths: List of module paths to search for tasks.
                       Defaults to standard task directories.
        """
        self.base_paths = base_paths or [
            "core.frameworks.langgraph.node_types.tool_nodes.task_tools.wrappers",
            "core.frameworks.langgraph.node_types.tool_nodes.task_tools.data"
        ]
        self._discovered_tasks: Dict[str, str] = {}
        self._loaded_tasks: Dict[str, bool] = {}  # Track what's been loaded
        self._discovery_done = False  # Lazy discovery flag
    
    def _ensure_discovery_done(self) -> None:
        """Ensure task discovery has been completed (lazy initialization)."""
        if not self._discovery_done:
            self._discover_tasks()
            self._discovery_done = True
    
    def _discover_tasks(self) -> None:
        """Discover all available tasks by scanning the base paths."""
        for base_path in self.base_paths:
            self._scan_module_path(base_path)
    
    def _scan_module_path(self, module_path: str) -> None:
        """Scan a specific module path for task modules."""
        try:
            # Convert module path to file system path
            module = importlib.import_module(module_path)
            if hasattr(module, '__file__') and module.__file__:
                module_dir = Path(module.__file__).parent
                self._scan_directory(module_dir, module_path)
        except ImportError as e:
            # Module doesn't exist or can't be imported
            print(f"Warning: Could not scan module path {module_path}: {e}")
    
    def _scan_directory(self, directory: Path, base_module_path: str) -> None:
        """Scan a directory for task modules."""
        if not directory.exists():
            return
            
        for file_path in directory.glob("*_tool.py"):
            # Convert file path to module path
            relative_path = file_path.relative_to(directory)
            module_path = str(relative_path).replace(os.sep, ".").replace(".py", "")
            full_module_path = f"{base_module_path}.{module_path}"
            
            # Extract task name from filename
            task_name = file_path.stem  # Remove .py extension
            
            # Check if this module actually contains a task
            if self._is_task_module(full_module_path):
                self._discovered_tasks[task_name] = full_module_path
    
    def _is_task_module(self, module_path: str) -> bool:
        """Check if a module contains a task by looking for build_* functions."""
        try:
            module = importlib.import_module(module_path)
            
            # Look for functions that start with 'build_'
            for name, obj in inspect.getmembers(module, inspect.isfunction):
                if name.startswith('build_'):
                    return True
            
            # Also check if module has a registration call
            source = inspect.getsource(module)
            if 'get_workflow_task_registry().register(' in source:
                return True
                
            return False
        except Exception:
            return False
    
    def ensure_tasks_registered(self, task_names: Iterable[str]) -> None:
        """
        Ensure that the specified tasks are registered (lazy loading based on config).
        
        Args:
            task_names: Iterable of task names that need to be available
            
        Raises:
            ImportError: If a task name cannot be found or loaded
        """
        # Ensure discovery is done (lazy initialization)
        self._ensure_discovery_done()
        
        for name in task_names:
            if name in self._loaded_tasks:
                continue  # Already loaded
                
            # Check if task is already registered
            from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import get_workflow_task_registry
            registry = get_workflow_task_registry()
            if name in registry.get_all_tools():
                self._loaded_tasks[name] = True
                continue
            
            # Try to find and load the task
            module_path = self._find_task_module(name)
            if not module_path:
                available = list(self._discovered_tasks.keys())
                raise ImportError(f"No module found for task '{name}'. Available tasks: {available}")
            
            # Import the module to trigger registration
            try:
                importlib.import_module(module_path)
                self._loaded_tasks[name] = True
            except Exception as e:
                raise ImportError(f"Failed to load task '{name}' from {module_path}: {e}")
    
    def _find_task_module(self, task_name: str) -> Optional[str]:
        """Find the module path for a given task name."""
        # Direct lookup in discovered tasks
        if task_name in self._discovered_tasks:
            return self._discovered_tasks[task_name]
        
        # Try variations of the task name
        variations = [
            task_name,
            f"{task_name}_tool",
            task_name.replace("_tool", ""),
        ]
        
        for variation in variations:
            if variation in self._discovered_tasks:
                return self._discovered_tasks[variation]
        
        return None
    
    def load_all_tasks(self) -> None:
        """
        Load all discovered tasks to ensure they are registered.
        This is useful for testing and development.
        """
        self._ensure_discovery_done()
        for name, module_path in self._discovered_tasks.items():
            try:
                importlib.import_module(module_path)
                self._loaded_tasks[name] = True
            except Exception as e:
                print(f"Warning: Failed to load task '{name}' from {module_path}: {e}")
    
    def get_discovered_tasks(self) -> Dict[str, str]:
        """Get all discovered tasks and their module paths."""
        self._ensure_discovery_done()
        return self._discovered_tasks.copy()
    
    def refresh_discovery(self) -> None:
        """Refresh the task discovery cache."""
        self._discovered_tasks.clear()
        self._loaded_tasks.clear()
        self._discovery_done = False
        self._discover_tasks()
        self._discovery_done = True

# Global dynamic loader instance
_dynamic_loader = DynamicTaskLoader()

def get_dynamic_task_loader() -> DynamicTaskLoader:
    """Get the global dynamic task loader instance."""
    return _dynamic_loader

def ensure_tasks_registered(task_names: Iterable[str]) -> None:
    """
    Convenience function that uses the dynamic loader.
    This maintains compatibility with the existing interface.
    """
    _dynamic_loader.ensure_tasks_registered(task_names)

def load_all_tasks() -> None:
    """
    Convenience function that loads all tasks using the dynamic loader.
    This maintains compatibility with the existing interface.
    """
    _dynamic_loader.load_all_tasks()

# Backward compatibility aliases
def ensure_tools_registered(tool_names: Iterable[str]) -> None:
    """Backward compatibility alias for ensure_tasks_registered."""
    ensure_tasks_registered(tool_names)

def load_all_tools() -> None:
    """Backward compatibility alias for load_all_tasks."""
    load_all_tasks()
