#!/usr/bin/env python3
"""
Slack Configuration Helper
Provides utilities for bot configuration and token management
"""

import os
from typing import Optional, Dict, Any

from core.tools.channels.slack.adapter import SlackAdapter

def get_bot_config(bot_id: str) -> Optional[Dict[str, Any]]:
    """Get bot configuration by ID"""
    adapter = SlackAdapter()
    return adapter.get_bot_config(bot_id)

def get_bot_token(bot_id: str) -> Optional[str]:
    """Get bot token by ID"""
    adapter = SlackAdapter()
    return adapter.get_app_token_for_bot(bot_id)

def get_socket_token(bot_id: str) -> Optional[str]:
    """Get socket token by ID"""
    adapter = SlackAdapter()
    return adapter.get_socket_token_for_bot(bot_id)

def is_socket_mode_enabled(bot_id: str) -> bool:
    """Check if socket mode is enabled for bot"""
    adapter = SlackAdapter()
    return adapter.is_socket_mode_enabled(bot_id)

def list_configured_bots() -> list:
    """List all configured bots"""
    adapter = SlackAdapter()
    return adapter.list_bots() 