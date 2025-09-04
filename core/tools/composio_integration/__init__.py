"""
Composio Integration Module

This module provides integration between Composio's 250+ tools and the AutoGen-based
agent tool system. It implements a lazy discovery pattern where agents can search
for and register Composio tools on-demand using the native Composio SDK.

Key Components:
- ComposioSearchWrapper: Wraps Composio's search functionality for agent use
- ComposioToolWrapper: Wraps individual Composio actions as AutoGen-style tools
- Tool discovery utilities for dynamic tool registration

Usage:
    from core.tools.composio_integration import ComposioSearchWrapper, ComposioToolWrapper
    
    # Create search wrapper
    search_tool = ComposioSearchWrapper()
    
    # Use in agent
    agent.agent_tools.register_tool("composio_search", search_tool)
"""

from typing import Dict, Any, Optional, List
import os

# Core classes
from core.tools.composio_integration.search_wrapper import ComposioSearchWrapper
from core.tools.composio_integration.composio_tool_wrap import ComposioToolWrapper

# Version info
__version__ = "1.0.0"
__author__ = "AutoGen + Composio Integration"

# Public API exports
__all__ = [
    # Core classes
    "ComposioSearchWrapper", 
    "ComposioToolWrapper",
    
    # Convenience functions
    "create_composio_search_tool",
    "create_composio_tool_wrapper",
]

def create_composio_search_tool() -> ComposioSearchWrapper:
    """
    Convenience function to create a ComposioSearchWrapper ready for agent use.
    
    Returns:
        ComposioSearchWrapper instance ready for agent registration
    """
    return ComposioSearchWrapper()

def create_composio_tool_wrapper(action_name: str) -> ComposioToolWrapper:
    """
    Convenience function to create a ComposioToolWrapper for a specific action.
    
    Args:
        action_name: Name of the Composio action to wrap
        
    Returns:
        ComposioToolWrapper instance ready for agent registration
    """
    return ComposioToolWrapper(action_name)

# Module-level configuration
DEFAULT_TOOLKITS = [
    "web_scraping",
    "data_extraction", 
    "file_operations",
    "api_integration",
    "automation"
]

# Error messages
ERROR_MESSAGES = {
    "no_api_key": "Composio API key required. Set COMPOSIO_API_KEY environment variable.",
    "search_failed": "Composio search failed. Check API key and network connection.",
    "tool_not_found": "Requested Composio tool not found or not accessible.",
    "registration_failed": "Failed to register Composio tool with agent.",
} 