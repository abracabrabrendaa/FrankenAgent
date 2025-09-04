"""
MCP Firecrawl Wrapper

Simple adapter for Firecrawl MCP server using the generic MCPToolWrapper.
Supports web scraping, batch processing, and structured data extraction.
"""

import os
from typing import Optional, Dict, Any
from core.tools.mcp_integration.infra.mcp_tool_wrap import MCPToolWrapper
import logging

logger = logging.getLogger("mcp_firecrawl_wrapper")

class MCPFirecrawlWrapper(MCPToolWrapper):
    """
    Simple wrapper for Firecrawl MCP server using the generic MCPToolWrapper.
    Supports web scraping and structured data extraction.
    """
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("FIRECRAWL_API_KEY")
        if not self.api_key:
            logger.error("Firecrawl API key required. Set FIRECRAWL_API_KEY environment variable.")
            raise RuntimeError("Firecrawl API key required. Set FIRECRAWL_API_KEY environment variable.")
        
        # Use the generic MCPToolWrapper with Firecrawl-specific configuration
        super().__init__(
            server_name="firecrawl-mcp",
            tool_name="firecrawl_scrape",
            env_vars={"FIRECRAWL_API_KEY": self.api_key},
            input_format="standard"  # Firecrawl expects standard MCP format
        ) 