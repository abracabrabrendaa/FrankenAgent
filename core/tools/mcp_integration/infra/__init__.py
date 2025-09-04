"""
MCP Integration Module

This module provides integration between MCP (Model Context Protocol) servers and the AutoGen-based
agent tool system. It implements a standardized pattern for connecting MCP servers to agents.

Key Components:
- MCPEventbriteWrapper: Wraps Eventbrite MCP server for agent use
- MCPToolWrapper: Generic wrapper for MCP server tools
- Tool discovery utilities for dynamic MCP tool registration

Usage:
    from core.tools.mcp_integration import MCPEventbriteWrapper, MCPToolWrapper
    
    # Create Eventbrite wrapper
    eventbrite_tool = MCPEventbriteWrapper()
    
    # Use in agent
    agent.agent_tools.register_tool("eventbrite_search", eventbrite_tool)
"""

from typing import Dict, Any, Optional, List
import os

# Core classes
from core.tools.mcp_integration.infra.eventbrite_wrapper import MCPEventbriteWrapper
from core.tools.mcp_integration.infra.firecrawl_wrapper import MCPFirecrawlWrapper
from core.tools.mcp_integration.infra.serpapi_wrapper import MCPSerpAPIWrapper
from core.tools.mcp_integration.infra.mcp_tool_wrap import MCPToolWrapper

# Version info
__version__ = "1.0.0"
__author__ = "AutoGen + MCP Integration"

# Public API exports
__all__ = [
    # Core classes
    "MCPEventbriteWrapper", 
    "MCPFirecrawlWrapper",
    "MCPSerpAPIWrapper",
    "MCPToolWrapper",
    
    # Convenience functions
    "create_eventbrite_tool",
    "create_firecrawl_tool",
    "create_serpapi_tool",
    "create_mcp_tool_wrapper",
]

def create_eventbrite_tool() -> MCPEventbriteWrapper:
    """
    Convenience function to create a MCPEventbriteWrapper ready for agent use.
    
    Returns:
        MCPEventbriteWrapper instance ready for agent registration
    """
    return MCPEventbriteWrapper()

def create_firecrawl_tool() -> MCPFirecrawlWrapper:
    """
    Convenience function to create a MCPFirecrawlWrapper ready for agent use.
    
    Returns:
        MCPFirecrawlWrapper instance ready for agent registration
    """
    return MCPFirecrawlWrapper()

def create_serpapi_tool() -> MCPSerpAPIWrapper:
    """
    Convenience function to create a MCPSerpAPIWrapper ready for agent use.
    
    Returns:
        MCPSerpAPIWrapper instance ready for agent registration
    """
    return MCPSerpAPIWrapper()

def create_mcp_tool_wrapper(server_name: str, tool_name: str) -> MCPToolWrapper:
    """
    Convenience function to create a MCPToolWrapper for a specific MCP server tool.
    
    Args:
        server_name: Name of the MCP server (e.g., "@mseep/eventbrite-mcp")
        tool_name: Name of the tool within the MCP server
        
    Returns:
        MCPToolWrapper instance ready for agent registration
    """
    return MCPToolWrapper(server_name, tool_name)

# Module-level configuration
DEFAULT_MCP_SERVERS = [
    "@mseep/eventbrite-mcp",
    "firecrawl-mcp",
    "@modelcontextprotocol/server-filesystem"
]

# Error messages
ERROR_MESSAGES = {
    "no_api_key": "Eventbrite API key required. Set EVENTBRITE_API_KEY environment variable.",
    "firecrawl_no_api_key": "Firecrawl API key required. Set FIRECRAWL_API_KEY environment variable.",
    "serpapi_no_api_key": "SerpAPI key required. Set SERPAPI_API_KEY environment variable.",
    "mcp_server_failed": "MCP server failed to start. Check server name and dependencies.",
    "tool_not_found": "Requested MCP tool not found or not accessible.",
    "registration_failed": "Failed to register MCP tool with agent.",
} 