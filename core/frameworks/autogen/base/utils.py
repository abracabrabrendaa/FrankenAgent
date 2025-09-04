"""
Utility functions for AutoGen compatibility.

This module provides helper functions for working with AutoGen streams and results.
"""

from typing import AsyncGenerator, List
from core.frameworks.autogen.core.streaming import CMResult
from core.frameworks.autogen.base.types import CMMessage
from core.frameworks.autogen.comms.messages import BaseChatMessage
from core.frameworks.autogen.comms.message_converter import get_message_converter


async def collect(stream: AsyncGenerator[BaseChatMessage, None]) -> CMResult:
    """
    Collect all messages from a stream into a CMResult object.
    
    This is useful when you need a final object instead of a stream,
    such as in tests or throw-away scripts.
    
    Args:
        stream: AsyncGenerator yielding BaseChatMessage objects
        
    Returns:
        CMResult: Complete result with all messages collected
    """
    converter = get_message_converter()
    messages: List[CMMessage] = []
    
    async for msg in stream:
        # Use unified converter for consistent message handling
        cm_msg = converter.to_cm_message(msg)
        messages.append(cm_msg)
    
    # Use unified converter for consistent result creation
    return converter.create_cm_result(messages) 