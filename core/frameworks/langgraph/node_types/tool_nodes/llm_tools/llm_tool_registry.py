#!/usr/bin/env python3
"""
LLM Tool Registry
Registry for LangChain tools (StructuredTool objects) with lazy loading
"""

from typing import Dict, Any, Optional, Iterable
from langchain_core.tools import BaseTool

class LLMToolRegistry:
    """Registry for LangChain tools (StructuredTool objects) with lazy loading"""
    
    def __init__(self, loader=None):
        self._tools: Dict[str, BaseTool] = {}
        # Lazy import to avoid circular dependencies
        self._loader = loader

    def register(self, name: str, tool: BaseTool) -> None:
        """Register a LangChain tool"""
        if name in self._tools:
            raise ValueError(f"LLM tool '{name}' already registered")
        self._tools[name] = tool

    def get_langchain_tool(self, name: str) -> BaseTool:
        """Get a LangChain tool with lazy loading"""
        # Try to get the tool from registry first
        if name in self._tools:
            return self._tools[name]
        
        # If not found, try to load it dynamically
        if self._loader:
            try:
                self._loader.ensure_tools_registered([name])
                # Try again after loading
                if name in self._tools:
                    return self._tools[name]
            except Exception as e:
                raise ValueError(f"LLM tool '{name}' not found and could not be loaded: {e}")
        
        raise ValueError(f"LLM tool '{name}' not registered")

    def get_all_tools(self) -> list[str]:
        """Get all registered LLM tool names"""
        return list(self._tools.keys())
    
    def ensure_tools_registered(self, tool_names: Iterable[str]) -> None:
        """Ensure that the specified LLM tools are registered using the loader."""
        if self._loader:
            self._loader.ensure_tools_registered(tool_names)
        else:
            # Fallback to manual loading if no loader is available
            from .dynamic_tool_loader import get_dynamic_tool_loader
            loader = get_dynamic_tool_loader()
            loader.ensure_tools_registered(tool_names)
    
    def load_all_tools(self) -> None:
        """Load all available LLM tools using the loader."""
        if self._loader:
            self._loader.load_all_tools()
        else:
            # Fallback to manual loading if no loader is available
            from .dynamic_tool_loader import get_dynamic_tool_loader
            loader = get_dynamic_tool_loader()
            loader.load_all_tools()
    
    def get_tools_for_llm(self, tool_names: Optional[Iterable[str]] = None) -> list[BaseTool]:
        """
        Get a list of LangChain tools for LLM binding.
        
        Args:
            tool_names: Optional list of specific tool names. If None, returns all tools.
            
        Returns:
            List of BaseTool objects ready for LLM binding
        """
        if tool_names is None:
            tool_names = self.get_all_tools()
        
        # Ensure all requested tools are registered
        self.ensure_tools_registered(tool_names)
        
        # Return the tools
        return [self.get_langchain_tool(name) for name in tool_names]

# Global LLM tool registry with dynamic loader
def _create_registry_with_loader() -> LLMToolRegistry:
    """Create registry with dynamic loader to avoid circular imports."""
    from .dynamic_tool_loader import get_dynamic_tool_loader
    loader = get_dynamic_tool_loader()
    return LLMToolRegistry(loader=loader)

_registry = _create_registry_with_loader()

def get_llm_tool_registry() -> LLMToolRegistry:
    """Get the global LLM tool registry"""
    return _registry

def register_llm_tool(tool_name: str, tool: BaseTool):
    """Register a LangChain tool in the global registry"""
    _registry.register(tool_name, tool)
