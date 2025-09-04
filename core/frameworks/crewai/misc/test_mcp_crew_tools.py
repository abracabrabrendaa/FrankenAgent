#!/usr/bin/env python3
"""
Test MCP CrewAI Tools

Simple test to verify that the MCP CrewAI tools work correctly.
"""

import os
from crew_core.mcp_crew_tools import (
    serpapi_search, 
    eventbrite_search, 
    validate_mcp_environment,
    get_available_mcp_tools
)
from dotenv import load_dotenv

load_dotenv()

def test_environment_validation():
    """Test environment variable validation"""
    print("🔍 Testing environment validation...")
    env_status = validate_mcp_environment()
    
    for tool_name, is_available in env_status.items():
        status = "✅" if is_available else "❌"
        print(f"  {status} {tool_name}: {'Available' if is_available else 'Missing API key'}")
    
    return env_status

def test_available_tools():
    """Test getting available tools"""
    print("\n📋 Available MCP tools:")
    tools = get_available_mcp_tools()
    for tool_name, description in tools.items():
        print(f"  - {tool_name}: {description}")

def test_serpapi_search():
    """Test SerpAPI search functionality"""
    print("\n🔍 Testing SerpAPI search...")
    
    if not os.getenv("SERPAPI_API_KEY"):
        print("❌ SERPAPI_API_KEY not found, skipping test")
        return
    
    try:
        result = serpapi_search("AI events Toronto 2024", gl="ca", hl="en")
        print(f"✅ SerpAPI search result (first 200 chars): {result[:200]}...")
        return True
    except Exception as e:
        print(f"❌ SerpAPI search failed: {e}")
        return False

def test_eventbrite_search():
    """Test Eventbrite search functionality"""
    print("\n🎫 Testing Eventbrite search...")
    
    if not (os.getenv("EVENTBRITE_API_KEY") or os.getenv("EVENTBRITE_TOKEN")):
        print("❌ EVENTBRITE_API_KEY/EVENTBRITE_TOKEN not found, skipping test")
        return
    
    try:
        result = eventbrite_search("Find tech meetups in Toronto next week")
        print(f"✅ Eventbrite search result (first 200 chars): {result[:200]}...")
        return True
    except Exception as e:
        print(f"❌ Eventbrite search failed: {e}")
        return False

def main():
    """Main test function"""
    print("🧪 Testing MCP CrewAI Tools")
    print("=" * 40)
    
    # Test environment validation
    env_status = test_environment_validation()
    
    # Test available tools
    test_available_tools()
    
    # Test individual tools
    serpapi_success = test_serpapi_search()
    eventbrite_success = test_eventbrite_search()
    
    # Summary
    print("\n📊 Test Summary:")
    print("=" * 20)
    print(f"Environment validation: {'✅' if any(env_status.values()) else '❌'}")
    print(f"SerpAPI search: {'✅' if serpapi_success else '❌'}")
    print(f"Eventbrite search: {'✅' if eventbrite_success else '❌'}")
    
    if serpapi_success or eventbrite_success:
        print("\n🎉 MCP CrewAI tools are working!")
    else:
        print("\n⚠️  Some tools failed. Check API keys and MCP server setup.")

if __name__ == "__main__":
    main() 