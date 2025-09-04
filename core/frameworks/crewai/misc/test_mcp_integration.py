#!/usr/bin/env python3
"""
Test MCP Integration
Simple test to verify MCP Eventbrite integration works
"""

import os
import asyncio

from core.tools.mcp_integration import MCPEventbriteWrapper
from dotenv import load_dotenv
load_dotenv()
async def test_mcp_eventbrite():
    """Test the MCP Eventbrite integration"""
    
    # Get API key from environment
    api_key = os.getenv("EVENTBRITE_TOKEN")
    if not api_key:
        print("❌ Set EVENTBRITE_API_KEY environment variable")
        return
    
    print("🧪 Testing MCP Eventbrite Integration")
    print("=" * 40)
    
    try:
        # Create MCP Eventbrite tool
        eventbrite_tool = MCPEventbriteWrapper()
        print("✅ MCP Eventbrite tool created successfully")
        
        # Test the tool
        print("🔍 Testing event search...")
        result = await eventbrite_tool.execute({
            "query": "Find tech meetups in Toronto next week"
        })
        
        print("📊 RESULT:")
        print("=" * 30)
        print(f"Success: {result.get('success', False)}")
        if result.get('success'):
            print(f"Data: {result.get('data', 'No data')[:200]}...")
        else:
            print(f"Error: {result.get('error', 'Unknown error')}")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_mcp_eventbrite()) 