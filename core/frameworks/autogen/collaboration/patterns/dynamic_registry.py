"""
Dynamic Pattern Registry - Auto-discovery and lazy loading of collaboration patterns

This module provides a dynamic registry that automatically discovers patterns
in the patterns folder and only loads the one needed based on configuration.
"""


import importlib
import inspect
from typing import Dict, Type, Any, Optional
from pathlib import Path


class DynamicPatternRegistry:
    """
    Dynamic registry that auto-discovers patterns and loads them on-demand.
    
    Scans the patterns directory for pattern classes and only loads
    the specific pattern requested by configuration.
    """
    
    def __init__(self):
        self._pattern_cache: Dict[str, Type] = {}
        self._discovered_patterns: Optional[Dict[str, str]] = None
        self._patterns_dir = Path(__file__).parent
    
    def _discover_patterns(self) -> Dict[str, str]:
        """
        Discover available patterns by scanning the patterns directory.
        
        Returns:
            Dict[str, str]: Mapping of pattern_name -> module_path
        """
        if self._discovered_patterns is not None:
            return self._discovered_patterns
        
        patterns = {}
        
        # Scan patterns directory for Python files
        for py_file in self._patterns_dir.glob("*.py"):
            if py_file.name.startswith("__") or py_file.name == "dynamic_registry.py":
                continue
                
            module_name = py_file.stem
            
            # Try to import and find pattern classes
            try:
                module = importlib.import_module(f"core.frameworks.autogen.collaboration.patterns.{module_name}")
                
                # Look for classes ending with "Pattern"
                for name, obj in inspect.getmembers(module, inspect.isclass):
                    if name.endswith("Pattern") and name != "BasePattern":
                        # Convert class name to pattern key (e.g., "RoundRobinPattern" -> "round_robin")
                        pattern_key = self._class_name_to_pattern_key(name)
                        patterns[pattern_key] = f"core.frameworks.autogen.collaboration.patterns.{module_name}"
                        break
                        
            except ImportError:
                # Skip files that can't be imported
                continue
        
        self._discovered_patterns = patterns
        return patterns
    
    def _class_name_to_pattern_key(self, class_name: str) -> str:
        """
        Convert class name to pattern key.
        
        Examples:
            "RoundRobinPattern" -> "round_robin"
            "SelectorPattern" -> "selector"
            "SwarmPattern" -> "swarm"
        """
        # Use centralized mapping if available
        from core.frameworks.autogen.collaboration.constants import PATTERN_CLASS_TO_TYPE
        if class_name in PATTERN_CLASS_TO_TYPE:
            return PATTERN_CLASS_TO_TYPE[class_name]
        
        # Fallback to dynamic conversion
        base_name = class_name.replace("Pattern", "")
        
        # Convert CamelCase to snake_case
        import re
        pattern_key = re.sub(r'(?<!^)(?=[A-Z])', '_', base_name).lower()
        
        return pattern_key
    
    def _load_pattern_class(self, pattern_name: str) -> Type:
        """
        Load a specific pattern class by name.
        
        Args:
            pattern_name: Name of the pattern to load
            
        Returns:
            Type: Pattern class
            
        Raises:
            ValueError: If pattern not found
        """
        if pattern_name in self._pattern_cache:
            return self._pattern_cache[pattern_name]
        
        patterns = self._discover_patterns()
        
        if pattern_name not in patterns:
            available = ", ".join(patterns.keys())
            raise ValueError(f"Pattern '{pattern_name}' not found. Available patterns: {available}")
        
        # Import the module and find the pattern class
        module_path = patterns[pattern_name]
        module = importlib.import_module(module_path)
        
        # Find the pattern class (should end with "Pattern")
        pattern_class = None
        for name, obj in inspect.getmembers(module, inspect.isclass):
            if name.endswith("Pattern") and name != "BasePattern":
                if self._class_name_to_pattern_key(name) == pattern_name:
                    pattern_class = obj
                    break
        
        if pattern_class is None:
            raise ValueError(f"Pattern class for '{pattern_name}' not found in {module_path}")
        
        # Cache the loaded class
        self._pattern_cache[pattern_name] = pattern_class
        return pattern_class
    
    def create_pattern(self, pattern_name: str, session_state: Dict[str, Any], config: Dict[str, Any]) -> Any:
        """
        Create a pattern instance by name.
        
        Args:
            pattern_name: Name of the pattern to create
            session_state: Session state for the pattern
            config: Configuration for the pattern
            
        Returns:
            Pattern instance
            
        Raises:
            ValueError: If pattern not found or invalid
        """
        pattern_class = self._load_pattern_class(pattern_name)
        
        try:
            # Try to instantiate with session_state and config
            return pattern_class(session_state, config)
        except Exception as e:
            raise ValueError(f"Failed to create pattern '{pattern_name}': {e}") from e
    
    def list_available_patterns(self) -> list[str]:
        """
        Get list of available pattern names.
        
        Returns:
            list[str]: List of available pattern names
        """
        return list(self._discover_patterns().keys())
    
    def pattern_exists(self, pattern_name: str) -> bool:
        """
        Check if a pattern exists.
        
        Args:
            pattern_name: Name of the pattern to check
            
        Returns:
            bool: True if pattern exists
        """
        return pattern_name in self._discover_patterns()
    
    def get_pattern_info(self, pattern_name: str) -> Dict[str, Any]:
        """
        Get information about a pattern.
        
        Args:
            pattern_name: Name of the pattern
            
        Returns:
            Dict[str, Any]: Pattern information
        """
        if not self.pattern_exists(pattern_name):
            return {"error": f"Pattern '{pattern_name}' not found"}
        
        try:
            pattern_class = self._load_pattern_class(pattern_name)
            patterns = self._discover_patterns()
            
            return {
                "name": pattern_name,
                "module": patterns[pattern_name],
                "class": pattern_class.__name__,
                "docstring": pattern_class.__doc__ or "No documentation available"
            }
        except Exception as e:
            return {"error": f"Failed to get pattern info: {e}"}


# Global registry instance
_pattern_registry = DynamicPatternRegistry()


def get_pattern_registry() -> DynamicPatternRegistry:
    """Get the global pattern registry instance."""
    return _pattern_registry


def create_pattern(pattern_name: str, session_state: Dict[str, Any], config: Dict[str, Any]) -> Any:
    """
    Create a pattern instance using the dynamic registry.
    
    Args:
        pattern_name: Name of the pattern to create
        session_state: Session state for the pattern
        config: Configuration for the pattern
        
    Returns:
        Pattern instance
    """
    return _pattern_registry.create_pattern(pattern_name, session_state, config)


def list_patterns() -> list[str]:
    """
    Get list of available patterns.
    
    Returns:
        list[str]: List of available pattern names
    """
    return _pattern_registry.list_available_patterns()


def pattern_exists(pattern_name: str) -> bool:
    """
    Check if a pattern exists.
    
    Args:
        pattern_name: Name of the pattern to check
        
    Returns:
        bool: True if pattern exists
    """
    return _pattern_registry.pattern_exists(pattern_name)
