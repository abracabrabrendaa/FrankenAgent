#!/usr/bin/env python3
"""
MCP CrewAI Tools

Simple function-based wrappers for MCP tools that are compatible with CrewAI.
These functions wrap the existing MCP infrastructure to provide CrewAI-compatible tools.
"""

import asyncio
import os
from typing import Dict, Any, Optional
from core.tools.mcp_integration import MCPEventbriteWrapper, MCPFirecrawlWrapper, MCPSerpAPIWrapper

# ============================================================================
# SERPAPI MCP TOOLS
# ============================================================================

def serpapi_search(query: str, gl: str = "us", hl: str = "en") -> str:
    """
    Search the web using SerpAPI MCP server.
    
    Args:
        query: Search query string
        gl: Geographic location (default: "us")
        hl: Language (default: "en")
    
    Returns:
        Formatted search results as string
    """
    try:
        # Create MCP tool
        mcp_tool = MCPSerpAPIWrapper()
        
        # Run the async function in a new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(mcp_tool.execute({
            "q": query,
            "gl": gl,
            "hl": hl
        }))
        loop.close()
        
        if result.get("success"):
            return result.get("data", "No search results found")
        else:
            return f"Search error: {result.get('error', 'Unknown error')}"
    except Exception as e:
        return f"Search failed: {str(e)}"

# ============================================================================
# EVENTBRITE MCP TOOLS
# ============================================================================

def eventbrite_search(query: str) -> str:
    """
    Search for events using Eventbrite MCP server.
    
    Args:
        query: Natural language search query (e.g., "Find tech meetups in Toronto next week")
    
    Returns:
        Formatted event results as string
    """
    try:
        # Create MCP tool
        mcp_tool = MCPEventbriteWrapper()
        
        # Run the async function in a new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(mcp_tool.execute({
            "query": query
        }))
        loop.close()
        
        if result.get("success"):
            return result.get("data", "No events found")
        else:
            return f"Event search error: {result.get('error', 'Unknown error')}"
    except Exception as e:
        return f"Event search failed: {str(e)}"

def eventbrite_get_event(event_id: str) -> str:
    """
    Get detailed information about a specific event using Eventbrite MCP server.
    
    Args:
        event_id: Eventbrite event ID
    
    Returns:
        Detailed event information as string
    """
    try:
        # Create MCP tool
        mcp_tool = MCPEventbriteWrapper()
        
        # Run the async function in a new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(mcp_tool.execute({
            "event_id": event_id
        }))
        loop.close()
        
        if result.get("success"):
            return result.get("data", "Event not found")
        else:
            return f"Event retrieval error: {result.get('error', 'Unknown error')}"
    except Exception as e:
        return f"Event retrieval failed: {str(e)}"

# ============================================================================
# FIRECRAWL MCP TOOLS
# ============================================================================

def firecrawl_scrape(url: str) -> str:
    """
    Scrape a webpage using Firecrawl MCP server.
    
    Args:
        url: URL to scrape
    
    Returns:
        Scraped content as string
    """
    try:
        # Create MCP tool
        mcp_tool = MCPFirecrawlWrapper()
        
        # Run the async function in a new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(mcp_tool.execute({
            "url": url
        }))
        loop.close()
        
        if result.get("success"):
            return result.get("data", "No content scraped")
        else:
            return f"Scraping error: {result.get('error', 'Unknown error')}"
    except Exception as e:
        return f"Scraping failed: {str(e)}"

def firecrawl_search(query: str) -> str:
    """
    Search and scrape web content using Firecrawl MCP server.
    
    Args:
        query: Search query to find and scrape content for
    
    Returns:
        Search and scraped results as string
    """
    try:
        # Create MCP tool
        mcp_tool = MCPFirecrawlWrapper()
        
        # Run the async function in a new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(mcp_tool.execute({
            "query": query
        }))
        loop.close()
        
        if result.get("success"):
            return result.get("data", "No search results found")
        else:
            return f"Search error: {result.get('error', 'Unknown error')}"
    except Exception as e:
        return f"Search failed: {str(e)}"

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def get_available_mcp_tools() -> Dict[str, str]:
    """
    Get list of available MCP tools with descriptions.
    
    Returns:
        Dictionary mapping tool names to descriptions
    """
    return {
        "serpapi_search": "Search the web using SerpAPI",
        "eventbrite_search": "Search for events using Eventbrite",
        "eventbrite_get_event": "Get detailed information about a specific event",
        "firecrawl_scrape": "Scrape content from a specific URL",
        "firecrawl_search": "Search and scrape web content"
    }

def validate_mcp_environment() -> Dict[str, bool]:
    """
    Validate that required environment variables are set for MCP tools.
    
    Returns:
        Dictionary mapping tool names to availability status
    """
    return {
        "serpapi_search": bool(os.getenv("SERPAPI_API_KEY")),
        "eventbrite_search": bool(os.getenv("EVENTBRITE_API_KEY") or os.getenv("EVENTBRITE_TOKEN")),
        "eventbrite_get_event": bool(os.getenv("EVENTBRITE_API_KEY") or os.getenv("EVENTBRITE_TOKEN")),
        "firecrawl_scrape": bool(os.getenv("FIRECRAWL_API_KEY")),
        "firecrawl_search": bool(os.getenv("FIRECRAWL_API_KEY"))
    } 