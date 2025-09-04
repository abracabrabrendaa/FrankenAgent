#!/usr/bin/env python3
"""
ScrapeGraph LLM Tool - LangChain wrapper for existing ScrapeGraphUtils
Reuses existing functionality without duplication
"""

from typing import Optional
from pydantic import BaseModel, Field
from langchain_core.tools import StructuredTool
from core.frameworks.langgraph.node_types.tool_nodes.llm_tools.llm_tool_registry import register_llm_tool

class ScrapeGraphArgs(BaseModel):
    """Arguments for ScrapeGraph tool"""
    url: str = Field(description="URL to scrape")
    prompt: str = Field(description="Extraction prompt for ScrapeGraph", default="Extract the main content")
    use_cache: bool = Field(description="Whether to use cached results", default=True)

def _scrape_url(url: str, prompt: str = "Extract the main content", use_cache: bool = True) -> str:
    """
    Scrape a URL using existing ScrapeGraphUtils functionality.
    
    Args:
        url: URL to scrape
        prompt: Extraction prompt for ScrapeGraph
        use_cache: Whether to use cached results
        
    Returns:
        Extracted content as string
    """
    try:
        # Import and use existing ScrapeGraphUtils
        from core.frameworks.crewai.tools.scrapegraph_oss_tool import ScrapeGraphUtils
        
        # Create instance (reuses all existing functionality)
        scraper = ScrapeGraphUtils()
        
        # Call existing method
        result = scraper.scrape_url(url, prompt, use_cache)
        
        if result['success']:
            # Return the content string from existing result structure
            data = result['data']
            if isinstance(data, dict):
                return data.get('content_str', str(data.get('content', '')))
            else:
                return str(data)
        else:
            return f"Scraping failed: {result.get('error', 'Unknown error')}"
            
    except Exception as e:
        return f"Error scraping {url}: {str(e)}"

# Create the LangChain StructuredTool
scrape_url_tool = StructuredTool.from_function(
    name="scrape_url",
    description="Scrape web pages with ScrapeGraphAI. Uses existing ScrapeGraphUtils with rate limiting and error handling.",
    func=_scrape_url,
    args_schema=ScrapeGraphArgs,
)

# Register the tool
register_llm_tool("scrape_url", scrape_url_tool)
