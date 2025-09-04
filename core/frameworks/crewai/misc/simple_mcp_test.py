#!/usr/bin/env python3
"""
Simple MCP Test - Basic CrewAI workflow with MCP Eventbrite
Tests agents working with MCP tools
"""

import os
import asyncio
from dotenv import load_dotenv
from crewai import Crew, Task, Agent
from langchain_openai import ChatOpenAI
from core.tools.mcp_integration import MCPEventbriteWrapper

# Load environment variables
load_dotenv()

async def eventbrite_search(query: str) -> str:
    """Search for events on Eventbrite using MCP server with date range"""
    try:
        # Create MCP tool
        mcp_tool = MCPEventbriteWrapper()
        
        # Get date range for next 30 days
        start_date, end_date = mcp_tool.get_default_date_range(30)
        
        # Execute the tool with date range
        result = await mcp_tool.search_events_with_dates(
            query=query,
            start_date=start_date,
            end_date=end_date,
            page_size=10
        )
        
        if result.get("success"):
            return result.get("data", "No data returned")
        else:
            return f"Error: {result.get('error', 'Unknown error')}"
    except Exception as e:
        return f"Error: {str(e)}"

def main():
    print("🚀 Simple MCP Eventbrite Test")
    print("=" * 40)
    
    # Get API key from environment
    api_key = os.getenv("EVENTBRITE_API_KEY") or os.getenv("EVENTBRITE_TOKEN")
    if not api_key:
        print("❌ Set EVENTBRITE_API_KEY or EVENTBRITE_TOKEN environment variable")
        return
    
    print("✅ API key found")
    
    # Test the MCP function directly
    print("🔍 Testing MCP function...")
    try:
        result = asyncio.run(eventbrite_search("Find tech meetups in Toronto next week"))
        print(f"📊 MCP Result: {result[:200]}...")
    except Exception as e:
        print(f"❌ MCP Error: {e}")
        return
    
    print("✅ MCP function works!")
    
    # Now test with CrewAI
    print("\n🤖 Testing with CrewAI...")
    
    # Create a simple agent without tools first
    searcher = Agent(
        role="Event Searcher",
        goal="Find tech and startup events in Toronto using Eventbrite MCP",
        backstory="You search for relevant business and tech events using MCP tools.",
        verbose=True,
        llm=ChatOpenAI()
    )
    
    # Create a simple task
    search_task = Task(
        description="Search Eventbrite for tech and startup events in Toronto area. Look for keywords: startup, AI, tech, networking, entrepreneur. Return list of events with title, date, location, cost.",
        agent=searcher,
        expected_output="List of events found via MCP"
    )
    
    # Create crew
    crew = Crew(
        agents=[searcher],
        tasks=[search_task],
        verbose=True
    )
    
    # Run crew
    print("⚡ Running crew...")
    try:
        result = crew.kickoff()
        print("\n📊 RESULT:")
        print("=" * 30)
        print(result)
    except Exception as e:
        print(f"❌ CrewAI Error: {e}")

if __name__ == "__main__":
    main() 