#!/usr/bin/env python3
"""
Channel Config Utilities - Centralized configuration loading for channels
"""

import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from core.tools.logging.core.manager import get_logger

def load_channel_config(config_path: str) -> Dict[str, Any]:
    """
    Load channel configuration from YAML file
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        Configuration dictionary
    """
    try:
        config_file = Path(config_path)
        if not config_file.exists():
            get_logger().emit("debug", message=f"Config file not found: {config_path}", category="channels")
            return {}
        
        with open(config_file, 'r') as f:
            config = yaml.safe_load(f)
        
        get_logger().emit("debug", message=f"Loaded channel config from: {config_path}", category="channels")
        return config or {}
        
    except Exception as e:
        get_logger().emit("debug", message=f"Error loading channel config from {config_path}: {e}", category="channels")
        return {}

def get_bot_mappings(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract bot mappings from configuration
    
    Args:
        config: Configuration dictionary
        
    Returns:
        Dictionary mapping bot_id to bot configuration
    """
    bot_mappings = {}
    bots_config = config.get('bots', {})
    
    # Handle both list format and dict format
    if isinstance(bots_config, list):
        # List format: [{"bot_id": "name", ...}, ...]
        for bot in bots_config:
            bot_id = bot.get('bot_id')
            if bot_id:
                bot_mappings[bot_id] = bot
                get_logger().emit("debug", message=f"Loaded bot mapping: {bot_id} → {bot.get('agent', 'unknown')}", category="channels")
    elif isinstance(bots_config, dict):
        # Dict format: {"bot_name": {"name": "...", "agent": "..."}, ...}
        for bot_id, bot_config in bots_config.items():
            bot_mappings[bot_id] = bot_config
            get_logger().emit("debug", message=f"Loaded bot mapping: {bot_id} → {bot_config.get('agent', 'unknown')}", category="channels")
    
    return bot_mappings

def get_channel_settings(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract channel settings from configuration
    
    Args:
        config: Configuration dictionary
        
    Returns:
        Channel settings dictionary
    """
    return config.get('settings', {})

def get_channel_tokens(config: Dict[str, Any]) -> Dict[str, str]:
    """
    Extract channel token mappings from configuration
    
    Args:
        config: Configuration dictionary
        
    Returns:
        Dictionary mapping channel names to token environment variables
    """
    return config.get('channel_tokens', {})

def get_session_id(user_id: str, channel_id: str, thread_ts: Optional[str] = None) -> str:
    """
    Generate a unique session/conversation ID for a user/channel/thread context.
    If thread_ts is provided, include it for thread-specific sessions.
    """
    if thread_ts:
        return f"{user_id}_{channel_id}_{thread_ts}"
    return f"{user_id}_{channel_id}"
