#!/usr/bin/env python3
"""
Response Wrapper - AutoGen compatibility layer

This module provides the Response wrapper that AutoGen expects for agent responses.
"""

from dataclasses import dataclass
from typing import Optional, List
from core.frameworks.autogen.comms.messages import TextMessage


@dataclass
class Response:
    """
    AutoGen wrapper for agent responses.
    
    This is the response format that AutoGen expects from agent.on_messages() calls.
    """
    chat_message: TextMessage
    inner_messages: Optional[List] = None
    
    def __post_init__(self):
        """Validate response structure"""
        if not isinstance(self.chat_message, TextMessage):
            raise ValueError("chat_message must be a TextMessage instance") 