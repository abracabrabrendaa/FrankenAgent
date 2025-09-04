"""
MCP SerpAPI Wrapper

Simple adapter for SerpAPI MCP server using the generic MCPToolWrapper.
Supports web search across multiple engines with location and language filtering.
"""

import os
from typing import Optional, Dict, Any
from core.tools.mcp_integration.infra.python_mcp_wrapper import PythonMCPToolWrapper
import logging

logger = logging.getLogger("mcp_serpapi_wrapper")

class MCPSerpAPIWrapper(PythonMCPToolWrapper):
    """
    Simple wrapper for SerpAPI MCP server using the generic MCPToolWrapper.
    Supports web search across multiple engines.
    """
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("SERPAPI_API_KEY")
        if not self.api_key:
            logger.error("SerpAPI API key required. Set SERPAPI_API_KEY environment variable.")
            raise RuntimeError("SerpAPI API key required. Set SERPAPI_API_KEY environment variable.")
        
        # Use the Python MCP wrapper with SerpAPI-specific configuration
        super().__init__(
            server_script="serpapi-mcp-server/src/serpapi-mcp-server/server.py",
            tool_name="search",
            env_vars={"SERPAPI_API_KEY": self.api_key}
        ) 