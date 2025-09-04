"""
Console sink plugin for automatic discovery and registration

This plugin wrapper imports the ConsoleSink from the main sinks directory
and provides the register function that the plugin system requires.
"""

from core.tools.logging.sinks.console_sink import ConsoleSink


class ConsoleSinkPlugin:
    """Plugin wrapper for ConsoleSink"""
    
    @staticmethod
    def register(logger, config: dict):
        """Register console sink plugin with the logging system"""
        # Get configuration values with defaults
        priority = config.get("priority", 100)
        is_sync = config.get("is_sync", False)
        enable_circuit_breaker = config.get("enable_circuit_breaker", True)
        
        # Create and register the sink
        sink = ConsoleSink()
        logger.register_sink(
            sink, 
            priority=priority, 
            is_sync=is_sync, 
            enable_circuit_breaker=enable_circuit_breaker
        )
        
        # Log successful registration
        logger.app_logger.info(f"Registered console sink plugin with priority={priority}, is_sync={is_sync}")


def register(logger, config: dict):
    """Entry point for console sink plugin"""
    ConsoleSinkPlugin.register(logger, config)


def is_available() -> bool:
    """Check if console sink plugin is available"""
    return True  # Console sink is always available
