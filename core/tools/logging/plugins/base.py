"""
Base classes for logging plugins

Provides abstract base classes for sink and listener plugins
with common functionality and interface definitions.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any

class BaseSinkPlugin(ABC):
    """Base class for sink plugins"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
    
    @staticmethod
    @abstractmethod
    def register(logger, config: Dict[str, Any]):
        """Register the sink plugin"""
        pass
    
    @staticmethod
    def is_available() -> bool:
        """Check if plugin is available (default: always available)"""
        return True

class BaseListenerPlugin(ABC):
    """Base class for listener plugins"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
    
    @staticmethod
    @abstractmethod
    def register(logger, config: Dict[str, Any]):
        """Register the listener plugin"""
        pass
    
    @staticmethod
    def is_available() -> bool:
        """Check if plugin is available (default: always available)"""
        return True 