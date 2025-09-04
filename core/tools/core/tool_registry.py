#!/usr/bin/env python3
"""
Tool Registry System
Provides base classes and decorators for tools in the current system.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Type
from dataclasses import dataclass
from core.tools.logging.core.manager import get_logger

logger = get_logger()

@dataclass
class ToolMetadata:
    """Metadata for registered tools"""
    name: str
    description: str
    category: str
    version: str = "1.0.0"
    author: str = "Unknown"
    tags: Optional[List[str]] = None
    config_schema: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []

class BaseTool(ABC):
    """Base class for all tools"""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Tool name"""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Tool description"""
        pass
    
    @property
    @abstractmethod
    def category(self) -> str:
        """Tool category (e.g., 'search', 'rag', 'utility')"""
        pass
    
    @abstractmethod
    async def execute(self, **kwargs) -> Any:
        """Execute the tool"""
        pass
    
    def get_config_schema(self) -> Dict[str, Any]:
        """Get configuration schema for this tool"""
        return {}
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate tool configuration"""
        return True
    
    def get_stats(self) -> Dict[str, Any]:
        """Get tool statistics (can be overridden by subclasses)"""
        return {
            "name": self.name,
            "category": self.category,
            "description": self.description
        }

def tool(metadata: Optional[ToolMetadata] = None):
    """Decorator for registering tools"""
    def decorator(cls: Type[BaseTool]) -> Type[BaseTool]:
        # Store metadata on the class using setattr to avoid linter issues
        if metadata:
            setattr(cls, '_tool_metadata', metadata)
        return cls
    return decorator
