#!/usr/bin/env python3
"""
Test SerpAPI CrewAI Tool Integration

Simple test to verify that SerpAPI MCP works with CrewAI using @tool decorator.
"""

import asyncio
import os
from crewai_tools.tools.base import BaseTool 
from crewai import Agent, Task, Crew
from langchain_openai import ChatOpenAI
from core.tools.mcp_integration import MCPSerpAPIWrapper
from dotenv import load_dotenv

load_dotenv()

@tool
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

def test_serpapi_tool_directly():
    """Test the SerpAPI tool function directly"""
    print("🔍 Testing SerpAPI tool directly...")
    
    if not os.getenv("SERPAPI_API_KEY"):
        print("❌ SERPAPI_API_KEY not found, skipping direct test")
        return False
    
    try:
        result = serpapi_search("AI events Toronto 2024", gl="ca", hl="en")
        print(f"✅ Direct test result (first 200 chars): {result[:200]}...")
        return True
    except Exception as e:
        print(f"❌ Direct test failed: {e}")
        return False

def create_serpapi_crew():
    """Create CrewAI crew with SerpAPI tool"""
    
    if not os.getenv("SERPAPI_API_KEY"):
        print("❌ SERPAPI_API_KEY not found")
        return None
    
    print("✅ Creating CrewAI agent with SerpAPI tool...")
    
    # Create agent with SerpAPI tool
    searcher = Agent(
        role="Web Search Specialist",
        goal="Find relevant information using SerpAPI web search",
        backstory="You search for relevant information using SerpAPI MCP tools.",
        verbose=True,
        tools=[serpapi_search],  # Using the @tool decorated function
        llm=ChatOpenAI()
    )
    
    # Create task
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

def test_crewai_integration():
    """Test CrewAI integration with SerpAPI tool"""
    print("\n🤖 Testing CrewAI integration...")
    
    try:
        # Create crew
        crew = create_serpapi_crew()
        if crew is None:
            return False
        
        # Run crew
        print("⚡ Running crew with SerpAPI tool...")
        result = crew.kickoff()
        
        print("\n📊 CrewAI Result:")
        print("=" * 30)
        print(result)
        
        return True
        
    except Exception as e:
        print(f"❌ CrewAI integration failed: {e}")
        return False

def main():
    """Main test function"""
    print("🧪 Testing SerpAPI CrewAI Tool Integration")
    print("=" * 50)
    
    # Test 1: Direct tool function
    direct_success = test_serpapi_tool_directly()
    
    # Test 2: CrewAI integration
    crewai_success = test_crewai_integration()
    
    # Summary
    print("\n📊 Test Summary:")
    print("=" * 20)
    print(f"Direct tool test: {'✅' if direct_success else '❌'}")
    print(f"CrewAI integration: {'✅' if crewai_success else '❌'}")
    
    if direct_success and crewai_success:
        print("\n🎉 SerpAPI CrewAI tool integration is working!")
    else:
        print("\n⚠️  Some tests failed. Check API keys and setup.")

if __name__ == "__main__":
    main() 