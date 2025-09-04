"""
MCP Eventbrite Wrapper

Simple adapter for Eventbrite MCP server using the generic MCPToolWrapper.
Supports date ranges, location, categories, and other search parameters.
"""

import os
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from core.tools.mcp_integration.infra.mcp_tool_wrap import MCPToolWrapper
import logging

logger = logging.getLogger("mcp_eventbrite_wrapper")

class MCPEventbriteWrapper(MCPToolWrapper):
    """
    Simple wrapper for Eventbrite MCP server using the generic MCPToolWrapper.
    Supports advanced search parameters including date ranges.
    """
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("EVENTBRITE_API_KEY") or os.getenv("EVENTBRITE_TOKEN")
        if not self.api_key:
            logger.error("Eventbrite API key required. Set EVENTBRITE_API_KEY or EVENTBRITE_TOKEN environment variable.")
            raise RuntimeError("Eventbrite API key required. Set EVENTBRITE_API_KEY or EVENTBRITE_TOKEN environment variable.")
        
        # Use the generic MCPToolWrapper with Eventbrite-specific configuration
        super().__init__(
            server_name="@mseep/eventbrite-mcp",
            tool_name="search_events",
            env_vars={"EVENTBRITE_API_KEY": self.api_key},
            input_format="direct"  # Eventbrite expects direct query format
        )
    
    async def search_events_with_dates(
        self, 
        query: str, 
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        location: Optional[Dict[str, Any]] = None,
        categories: Optional[list] = None,
        price: Optional[str] = None,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """
        Search for events with date range and other parameters.
        
        Args:
            query: Search query (e.g., "tech meetups")
            start_date: Start date in ISO format (e.g., "2024-01-01T00:00:00Z")
            end_date: End date in ISO format (e.g., "2024-12-31T23:59:59Z")
            location: Location dict with latitude, longitude, within
            categories: List of category IDs
            price: "free" or "paid"
            page_size: Number of results (max 100)
        """
        # Build search parameters
        search_params = {"query": query}
        
        if start_date:
            search_params["start_date"] = start_date
        if end_date:
            search_params["end_date"] = end_date
        if location:
            search_params["location"] = str(location)  # Convert to string
        if categories:
            search_params["categories"] = str(categories)  # Convert to string
        if price:
            search_params["price"] = price
        if page_size:
            search_params["page_size"] = str(page_size)  # Convert to string
            
        return await self.execute(search_params)
    
    def get_default_date_range(self, days_ahead: int = 30) -> tuple[str, str]:
        """
        Get default date range for the next N days.
        
        Args:
            days_ahead: Number of days to look ahead
            
        Returns:
            Tuple of (start_date, end_date) in ISO format
        """
        now = datetime.now()
        start_date = now.isoformat() + "Z"
        end_date = (now + timedelta(days=days_ahead)).isoformat() + "Z"
        return start_date, end_date 