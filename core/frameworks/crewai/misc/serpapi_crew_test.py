#!/usr/bin/env python3
"""
SerpAPI MCP Bridge for CrewAI
Simple bridge to connect SerpAPI MCP server with CrewAI using proper integration pattern
"""

import os
import asyncio
from typing import Dict, Any, List
from crewai import Agent, Task, Crew
from langchain_openai import ChatOpenAI
from crew_core.serpapi_tool import SerpAPISearchTool
from dotenv import load_dotenv
load_dotenv()

def create_serpapi_search_crew():
    """Create CrewAI crew with SerpAPI MCP tools"""
    
    # Check if API key exists
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
        print("❌ SERPAPI_API_KEY not found in environment")
        return None
    
    print("✅ SerpAPI tool created using working SerpAPISearchTool class")
    
    # Create agents with SerpAPI tool
    searcher = Agent(
        role="Web Search Specialist",
        goal="Find relevant information using SerpAPI web search",
        backstory="You search for relevant information using SerpAPI tools.",
        verbose=True,
        tools=[SerpAPISearchTool()],
        llm=ChatOpenAI()
    )
    
    # Create tasks
    search_task = Task(
        description="Search for AI events and tech meetups in Toronto area. Use the serpapi_search tool to find events with keywords: AI, tech, startup, networking, entrepreneur. Return list of events with title, link, and description.",
        agent=searcher,
        expected_output="List of events found via SerpAPI"
    )
    
    # Create crew
    crew = Crew(
        agents=[searcher],
        tasks=[search_task],
        verbose=True
    )
    
    return crew

def main():
    """Main function to test MCP SerpAPI integration"""
    
    # Get API key from environment
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
        print("❌ Set SERPAPI_API_KEY environment variable")
        return
    
    print("🚀 SerpAPI CrewAI Test")
    print("=" * 40)
    
    try:
        # Create crew with SerpAPI tools
        crew = create_serpapi_search_crew()
        if crew is None:
            return
        
        # Run crew
        print("⚡ Running crew with SerpAPI tools...")
        result = crew.kickoff()
        
        print("\n📊 RESULT:")
        print("=" * 30)
        print(result)
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main() 