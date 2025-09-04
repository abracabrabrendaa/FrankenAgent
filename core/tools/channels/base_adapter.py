#!/usr/bin/env python3
"""
Base Channel Adapter - Abstract base class for all channel adapters
"""

from abc import ABC, abstractmethod
from typing import Dict, Any

class BaseChannelAdapter(ABC):
    """Abstract base class for all channel adapters"""
    
    @abstractmethod
    async def route_message(self, source_id: str, message_data: dict) -> str:
        """
        Route incoming message to appropriate agent
        
        Args:
            source_id: Identifier for the message source (e.g., bot_id, user_id)
            message_data: Message data from the channel
            
        Returns:
            Response text to send back to the channel
        """
        pass
    
    @abstractmethod
    async def send_message(self, target_id: str, message: str) -> bool:
        """
        Send message through this channel
        
        Args:
            target_id: Target identifier (e.g., channel_id, user_id)
            message: Message text to send
            
        Returns:
            True if message sent successfully, False otherwise
        """
        pass
    
    def get_channel_type(self) -> str:
        """Get the channel type identifier"""
        return self.__class__.__name__.lower().replace('adapter', '') 