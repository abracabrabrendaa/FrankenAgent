# crew_core/serpapi_tool.py

import os
from typing import Type
from serpapi import GoogleSearch
from dotenv import load_dotenv
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

load_dotenv()

class SerpAPISearchToolSchema(BaseModel):
    """Schema for SerpAPI search parameters"""
    query: str = Field(..., description="Search query to find events")
    gl: str = Field(default="ca", description="Country code (default: ca for Canada)")
    hl: str = Field(default="en", description="Language code (default: en for English)")

class SerpAPISearchTool(BaseTool):
    name: str = "serpapi_search"
    description: str = "Search the web using SerpAPI with enhanced location targeting for GTA events"
    args_schema: Type[BaseModel] = SerpAPISearchToolSchema

    def _run(self, query: str, gl: str = "ca", hl: str = "en") -> str:
        # Enhanced location targeting for GTA events
        location_enhanced_query = f"{query} Toronto GTA Ontario Canada"
        
        params = {
            "q": location_enhanced_query,
            "gl": gl,  # Canada
            "hl": hl,  # English
            "location": "Toronto, Ontario, Canada",  # Explicit location targeting
            "api_key": os.getenv("SERPAPI_API_KEY")
        }
        search = GoogleSearch(params)
        results = search.get_dict()
        return str(results)
