"""
Summary sink plugin for logging system

Provides universal workflow summary generation functionality as a sink.
"""

from typing import Dict, Any
from core.tools.logging.plugins.base import BaseSinkPlugin

class SummarySinkPlugin(BaseSinkPlugin):
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
    
    @staticmethod
    def register(logger, config: Dict[str, Any]):
        """Register SummarySink plugin"""
        from core.tools.logging.sinks.summary_sink import SummarySink
        logger.register_sink(SummarySink())
    
    @staticmethod
    def is_available() -> bool:
        """Check if SummarySink is available"""
        return True  # Always available

# Plugin registration function
def register(logger, config: Dict[str, Any]):
    """Entry point for SummarySink plugin"""
    SummarySinkPlugin.register(logger, config)
