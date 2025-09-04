#!/usr/bin/env python3
"""
MCP Eventbrite Bridge for CrewAI
Simple bridge to connect Eventbrite MCP server with CrewAI using proper integration pattern
"""

import os
import asyncio
from typing import Dict, Any, List
from crewai import Agent, Task, Crew
from langchain_openai import ChatOpenAI
from core.tools.mcp_integration import MCPEventbriteWrapper
from dotenv import load_dotenv
load_dotenv()

def eventbrite_search(query: str) -> str:
    """Search for events on Eventbrite using MCP server"""
    try:
        # Create MCP tool
        mcp_tool = MCPEventbriteWrapper()
        
        # Run the async function in a new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(mcp_tool.execute({"query": query}))
        loop.close()
        
        if result.get("success"):
            return result.get("data", "No data returned")
        else:
            return f"Error: {result.get('error', 'Unknown error')}"
    except Exception as e:
        return f"Error: {str(e)}"

def create_event_search_crew():
    """Create CrewAI crew with Eventbrite MCP tools"""
    
    # Create MCP Eventbrite tool function
    eventbrite_tool = eventbrite_search
    
    print("✅ Eventbrite MCP tool created using proper integration pattern")
    
    # Create agents with MCP tools
    searcher = Agent(
        role="Event Searcher",
        goal="Find tech and startup events in Toronto using Eventbrite MCP",
        backstory="You search for relevant business and tech events using MCP tools.",
        verbose=True,
        tools=[eventbrite_tool],
        llm=ChatOpenAI()
    )
    
    scorer = Agent(
        role="Event Scorer", 
        goal="Score events and pick the best ones",
        backstory="You evaluate event quality and relevance.",
        verbose=True,
        tools=[eventbrite_tool],
        llm=ChatOpenAI()
    )
    
    # Create tasks
    search_task = Task(
        description="Search Eventbrite for tech and startup events in Toronto area. Use the eventbrite_search tool to find events with keywords: startup, AI, tech, networking, entrepreneur. Return list of events with title, date, location, cost.",
        agent=searcher,
        expected_output="List of events found via MCP"
    )
    
    score_task = Task(
        description="Score the events using basic criteria. Pick top 3 events and explain why they were selected.",
        agent=scorer,
        expected_output="Top 3 events with scores and reasoning"
    )
    
    # Create crew
    crew = Crew(
        agents=[searcher, scorer],
        tasks=[search_task, score_task],
        verbose=True
    )
    
    return crew

def main():
    """Main function to test MCP Eventbrite integration"""
    
    # Get API key from environment
    api_key = os.getenv("EVENTBRITE_API_KEY") or os.getenv("EVENTBRITE_TOKEN")
    if not api_key:
        print("❌ Set EVENTBRITE_API_KEY or EVENTBRITE_TOKEN environment variable")
        return
    
    print("🚀 MCP Eventbrite CrewAI Test")
    print("=" * 40)
    
    try:
        # Create crew with MCP tools
        crew = create_event_search_crew()
        
        # Run crew
        print("⚡ Running crew with MCP Eventbrite tools...")
        result = crew.kickoff()
        
        print("\n📊 RESULT:")
        print("=" * 30)
        print(result)
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main() 