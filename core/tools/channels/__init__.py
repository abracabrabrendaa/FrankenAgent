#!/usr/bin/env python3
"""
Channel Adapters Package - Unified interface for different communication channels
"""

from core.tools.channels.base_adapter import BaseChannelAdapter
from core.tools.channels.registry import ChannelRegistry, channel_registry
from core.tools.channels.config_utils import load_channel_config, get_bot_mappings, get_session_id

# Slack Integration
from core.tools.channels.slack.adapter import SlackAdapter

# Auto-load channel adapters to ensure they are registered
try:
    from core.tools.channels.slack.adapter import SlackAdapter
except ImportError:
    pass  # Slack adapter not available

__all__ = [
    'BaseChannelAdapter', 
    'ChannelRegistry', 
    'channel_registry',
    'load_channel_config',
    'get_bot_mappings', 
    'get_session_id'
] 