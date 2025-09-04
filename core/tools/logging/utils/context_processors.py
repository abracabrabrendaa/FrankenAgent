"""
Context Processors for unified logging system

Provides automatic context injection into all log events.
Configures structlog with custom context processor for ambient observability.
"""

import structlog
from core.tools.logging.utils.context import get_current_context

def inject_context(logger, method_name, event_dict):
    """Inject current context into all log events"""
    context = get_current_context()
    event_dict.update(context)
    return event_dict

def configure_context_processors():
    """Configure structlog processors for automatic context injection"""
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            inject_context,  # Custom context processor
            structlog.processors.JSONRenderer(),
        ]
    ) 