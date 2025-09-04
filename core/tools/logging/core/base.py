"""
Base classes for the logging system
"""

from typing import Dict, Any

class BaseSink:
    """Base class for all logging sinks"""
    def handle(self, event: Dict[str, Any]):
        """Handle an event - must be implemented by subclasses"""
        raise NotImplementedError
    
    def flush(self):
        """Flush any buffered events - optional method for subclasses"""
        pass 

class BaseListener:
    """Base class for all logging listeners"""
    def handle(self, event: Dict[str, Any]):
        """Handle an event - must be implemented by subclasses"""
        raise NotImplementedError 