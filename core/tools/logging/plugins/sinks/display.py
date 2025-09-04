"""
Display sink plugin for logging system

Provides display output functionality as a plugin.
"""

from typing import Dict, Any
from core.tools.logging.plugins.base import BaseSinkPlugin

class DisplaySinkPlugin(BaseSinkPlugin):
    @staticmethod
    def register(logger, config: Dict[str, Any]):
        """Register display sink plugin with consistent priority and sync behavior"""
        from core.tools.logging.sinks.display_sink import DisplaySink
        
        # Display sink always runs with consistent priority and sync behavior
        priority = 100  # Standard priority for display sink
        is_sync = False  # Always async for consistent behavior
        
        # Get variant preference from config or default to console
        variant_pref = config.get("variant_pref", ["console"])
        
        # Diagnostic logging to help debug registration
        import logging
        logging.getLogger("app").info(
            f"Registering DisplaySink plugin: priority={priority}, "
            f"is_sync={is_sync}, variants={variant_pref}"
        )
        
        logger.register_sink(
            DisplaySink(variant_pref=variant_pref), 
            priority=priority, 
            is_sync=is_sync
        )
    
    @staticmethod
    def is_available() -> bool:
        """Check if display sink is available"""
        return True  # Always available

# Plugin registration function
def register(logger, config: Dict[str, Any]):
    """Entry point for display sink plugin"""
    DisplaySinkPlugin.register(logger, config) 