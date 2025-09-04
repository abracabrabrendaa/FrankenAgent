#!/usr/bin/env python3
"""
Dynamic Tool Loader - Convention-based LLM tool discovery
Discovers LangChain tools (StructuredTool objects) for LLM tool-calling
"""

import os
import importlib
import inspect
from typing import Dict, List, Iterable, Optional, Any
from pathlib import Path

# Lazy import to avoid circular dependencies

class DynamicToolLoader:
    """
    Dynamic tool loader that discovers LLM tools by convention.
    
    Convention:
    - Files matching *_tool.py pattern in llm_tools directory
    - Functions that return StructuredTool objects
    - Module-level registration with get_llm_tool_registry()
    
    Lazy instantiation: Only discovers and loads tools when requested via config.
    """
    
    def __init__(self, base_paths: Optional[List[str]] = None):
        """
        Initialize the dynamic loader with lazy discovery.
        
        Args:
            base_paths: List of module paths to search for LLM tools.
                       Defaults to standard LLM tool directories.
        """
        self.base_paths = base_paths or [
            "core.frameworks.langgraph.node_types.tool_nodes.llm_tools.tools"
        ]
        self._discovered_tools: Dict[str, str] = {}
        self._loaded_tools: Dict[str, bool] = {}  # Track what's been loaded
        self._discovery_done = False  # Lazy discovery flag
    
    def _ensure_discovery_done(self) -> None:
        """Ensure tool discovery has been completed (lazy initialization)."""
        if not self._discovery_done:
            self._discover_tools()
            self._discovery_done = True
    
    def _discover_tools(self) -> None:
        """Discover all available LLM tools by scanning the base paths."""
        for base_path in self.base_paths:
            self._scan_module_path(base_path)
    
    def _scan_module_path(self, module_path: str) -> None:
        """Scan a specific module path for LLM tool modules."""
        try:
            # Convert module path to file system path
            module = importlib.import_module(module_path)
            if hasattr(module, '__file__') and module.__file__:
                module_dir = Path(module.__file__).parent
                self._scan_directory(module_dir, module_path)
            else:
                # Handle namespace packages - use the current file's directory
                current_dir = Path(__file__).parent
                if module_path.endswith('.tools'):
                    target_dir = current_dir / 'tools'
                else:
                    target_dir = current_dir
                
                if target_dir.exists():
                    self._scan_directory(target_dir, module_path)
        except ImportError as e:
            # Module doesn't exist or can't be imported
            print(f"Warning: Could not scan module path {module_path}: {e}")
        except Exception as e:
            print(f"Error scanning module path {module_path}: {e}")
    
    def _scan_directory(self, directory: Path, base_module_path: str) -> None:
        """Scan a directory for LLM tool modules."""
        if not directory.exists():
            return
            
        for file_path in directory.glob("*_tool.py"):
            # Extract tool name from filename
            tool_name = file_path.stem  # Remove .py extension
            
            # Construct the full module path correctly
            full_module_path = f"{base_module_path}.{tool_name}"
            
            # Check if this module actually contains an LLM tool
            if self._is_llm_tool_module(full_module_path):
                self._discovered_tools[tool_name] = full_module_path
    
    def _is_llm_tool_module(self, module_path: str) -> bool:
        """Check if a module contains an LLM tool by looking for StructuredTool objects."""
        try:
            module = importlib.import_module(module_path)
            
            # Look for StructuredTool objects (including module-level variables)
            for name, obj in inspect.getmembers(module):
                # Check if it's a StructuredTool instance
                if self._is_structured_tool(obj):
                    return True
                        
            return False
        except Exception:
            return False
    
    def _is_structured_tool(self, obj: Any) -> bool:
        """Check if an object is or returns a StructuredTool."""
        try:
            # Check if it's already a StructuredTool instance
            from langchain_core.tools import StructuredTool, BaseTool
            if isinstance(obj, (StructuredTool, BaseTool)):
                return True
            
            # Check if it's a function that returns a StructuredTool
            if inspect.isfunction(obj):
                # Try to get return annotation
                sig = inspect.signature(obj)
                if sig.return_annotation != inspect.Signature.empty:
                    return_annotation = str(sig.return_annotation)
                    if 'StructuredTool' in return_annotation or 'BaseTool' in return_annotation:
                        return True
                
                # Check function name patterns
                if obj.__name__.startswith(('get_', 'create_', 'build_')) and 'tool' in obj.__name__.lower():
                    return True
            
            return False
        except Exception:
            return False
    
    def discover_tools(self) -> Dict[str, str]:
        """
        Discover all available LLM tools.
        
        Returns:
            Dict mapping tool names to module paths
        """
        self._ensure_discovery_done()
        return self._discovered_tools.copy()
    
    def ensure_tools_registered(self, tool_names: Iterable[str]) -> None:
        """
        Ensure that the specified LLM tools are registered using the loader.
        
        Args:
            tool_names: Iterable of tool names to ensure are registered
        """
        # Ensure discovery is done (lazy initialization)
        self._ensure_discovery_done()
        
        for name in tool_names:
            if name in self._loaded_tools:
                continue  # Already loaded
                
            # Check if tool is already registered
            from core.frameworks.langgraph.node_types.tool_nodes.llm_tools.llm_tool_registry import get_llm_tool_registry
            registry = get_llm_tool_registry()
            if name in registry.get_all_tools():
                self._loaded_tools[name] = True
                continue
            
            # Try to find and load the tool
            module_path = self._find_tool_module(name)
            if not module_path:
                available = list(self._discovered_tools.keys())
                raise ImportError(f"No module found for LLM tool '{name}'. Available tools: {available}")
            
            # Import the module to trigger registration
            try:
                importlib.import_module(module_path)
                self._loaded_tools[name] = True
            except Exception as e:
                raise ImportError(f"Failed to load LLM tool '{name}' from {module_path}: {e}")
    
    def _find_tool_module(self, tool_name: str) -> Optional[str]:
        """Find the module path for a given tool name."""
        # Direct lookup in discovered tools
        if tool_name in self._discovered_tools:
            return self._discovered_tools[tool_name]
        
        # Try variations of the tool name
        variations = [
            tool_name,
            f"{tool_name}_tool",
            tool_name.replace("_tool", ""),
        ]
        
        for variation in variations:
            if variation in self._discovered_tools:
                return self._discovered_tools[variation]
        
        return None
    
    def load_all_tools(self) -> None:
        """
        Load all discovered LLM tools to ensure they are registered.
        This is useful for testing and development.
        """
        self._ensure_discovery_done()
        for name, module_path in self._discovered_tools.items():
            try:
                importlib.import_module(module_path)
                self._loaded_tools[name] = True
            except Exception as e:
                print(f"Warning: Failed to load LLM tool '{name}' from {module_path}: {e}")
    
    def get_discovered_tools(self) -> Dict[str, str]:
        """Get all discovered LLM tools and their module paths."""
        self._ensure_discovery_done()
        return self._discovered_tools.copy()
    
    def refresh_discovery(self) -> None:
        """Refresh the LLM tool discovery cache."""
        self._discovered_tools.clear()
        self._loaded_tools.clear()
        self._discovery_done = False
        self._discover_tools()
        self._discovery_done = True

# Global dynamic loader instance
_dynamic_loader = DynamicToolLoader()

def get_dynamic_tool_loader() -> DynamicToolLoader:
    """Get the global dynamic tool loader instance."""
    return _dynamic_loader
