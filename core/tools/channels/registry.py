#!/usr/bin/env python3
"""
Channel Registry - Central registry for channel adapters
"""

import importlib

from typing import Dict
from core.tools.channels.base_adapter import BaseChannelAdapter
from core.tools.logging.core.manager import get_logger

class ChannelRegistry:
    """Central registry for channel adapters"""
    
    def __init__(self):
        self._adapters: Dict[str, BaseChannelAdapter] = {}
    
    def register_adapter(self, channel_type: str, adapter: BaseChannelAdapter) -> None:
        """
        Register a channel adapter
        
        Args:
            channel_type: Type identifier for the channel (e.g., 'slack', 'web')
            adapter: Channel adapter instance
        """
        self._adapters[channel_type] = adapter
        get_logger().emit("debug", message=f"Registered channel adapter: {channel_type}", category="channels")
    
    def get_adapter(self, channel_type: str) -> BaseChannelAdapter:
        """
        Get channel adapter by type
        
        Args:
            channel_type: Type identifier for the channel
            
        Returns:
            Channel adapter instance
            
        Raises:
            KeyError: If channel type not registered
        """
        if channel_type not in self._adapters:
            # Try to auto-load the adapter
            if self.ensure_adapter_registered(channel_type):
                # Check again after loading
                if channel_type in self._adapters:
                    return self._adapters[channel_type]
            
            raise KeyError(f"Channel type '{channel_type}' not registered. Available: {list(self._adapters.keys())}")
        return self._adapters[channel_type]
    
    def list_channels(self) -> list:
        """List all registered channel types"""
        return list(self._adapters.keys())
    
    def is_registered(self, channel_type: str) -> bool:
        """Check if a channel type is registered"""
        return channel_type in self._adapters
    
    def unregister_adapter(self, channel_type: str) -> bool:
        """
        Unregister a channel adapter
        
        Args:
            channel_type: Type identifier for the channel
            
        Returns:
            True if adapter was registered and removed, False otherwise
        """
        if channel_type in self._adapters:
            del self._adapters[channel_type]
            get_logger().emit("debug", message=f"Unregistered channel adapter: {channel_type}", category="channels")
            return True
        return False
    
    def ensure_adapter_registered(self, channel_type: str) -> bool:
        """
        Ensure a channel adapter is registered, loading it if necessary
        
        Args:
            channel_type: Type identifier for the channel (e.g., 'slack')
            
        Returns:
            True if adapter is now registered, False otherwise
        """
        if self.is_registered(channel_type):
            return True
        
        # Try to load from common locations
        possible_paths = [
            f"core.tools.channels.{channel_type}.adapter",
            f"core.tools.channels.{channel_type}"
        ]
        
        for module_path in possible_paths:
            try:
                module = importlib.import_module(module_path)
                get_logger().emit("debug", message=f"Loaded channel adapter from: {module_path}", category="channels")
                return True
            except ImportError:
                continue
        
        get_logger().emit("debug", message=f"Failed to load channel adapter for type: {channel_type}", category="channels")
        return False

# Global registry instance
channel_registry = ChannelRegistry() 