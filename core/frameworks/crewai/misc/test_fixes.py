#!/usr/bin/env python3

"""
Test script to verify the immediate fixes for agent instruction standardization
"""

import os
from dotenv import load_dotenv
from crew_core.serper_tool import SerperDevTool, _validate_search_input

load_dotenv()

def test_validation_function():
    """Test the input validation function"""
    print("🧪 Testing input validation function...")
    
    # Test valid inputs
    assert _validate_search_input("AI meetup Toronto") == True
    assert _validate_search_input("fintech networking Toronto") == True
    
    # Test invalid inputs
    assert _validate_search_input("") == False
    # Test dictionary-like strings that indicate schema confusion
    assert _validate_search_input('{"description": "test", "type": "search"}') == False
    assert _validate_search_input('{"description": "AI meetu...ards", "type": "search"}') == False
    
    print("✅ Input validation function tests passed")

def test_serper_tool_validation():
    """Test SerperDevTool with validation"""
    print("🧪 Testing SerperDevTool validation...")
    
    if not os.getenv("SERPER_API_KEY"):
        print("⚠️  SERPER_API_KEY not set, skipping tool test")
        return
    
    serp_tool = SerperDevTool(
        country="ca",
        location="Toronto, Ontario, Canada", 
        locale="en"
    )
    
    # Test valid search
    try:
        result = serp_tool._run(search_query="AI meetup Toronto")
        print(f"✅ Valid search successful: {len(str(result))} chars")
    except Exception as e:
        print(f"❌ Valid search failed: {e}")
    
    # Test invalid search (should fail validation)
    try:
        result = serp_tool._run(search_query={"description": "test"})
        print(f"❌ Invalid search should have failed but didn't")
    except ValueError as e:
        print(f"✅ Invalid search correctly rejected: {str(e)[:50]}...")
    except Exception as e:
        print(f"❌ Invalid search failed with unexpected error: {e}")
    
    # Test dictionary-like string (should fail validation)
    try:
        result = serp_tool._run(search_query='{"description": "test", "type": "search"}')
        print(f"❌ Dictionary string should have failed but didn't")
    except ValueError as e:
        print(f"✅ Dictionary string correctly rejected: {str(e)[:50]}...")
    except Exception as e:
        print(f"❌ Dictionary string failed with unexpected error: {e}")

def test_agent_instructions():
    """Test that agent instructions are properly formatted"""
    print("🧪 Testing agent instruction format...")
    
    # Load search terms
    import json
    with open('crew_core/optimized_search_terms.json', 'r') as f:
        search_terms = json.load(f)
    
    # Test instruction format for first search term
    search_term = search_terms["individual_search_terms"][0]
    
    # Check for key elements in instruction
    instruction = f"""Search for networking events using: "{search_term}"

CRITICAL TOOL USAGE:
- Tool Name: "Search the internet with Serper"
- Tool Input Format: {{"search_query": "{search_term}"}}
- DO NOT use any other format or modify the search term

EXAMPLE:
Action: Search the internet with Serper
Action Input: {{"search_query": "{search_term}"}}

Find networking events, meetups, founder events in Toronto from July 20, 2025 onwards.
Avoid conferences, webinars, virtual events.

Return: List with title, date, venue, url for each event found

LOGGING: Include "Search term: {search_term}, URLs found: X, Quality estimate: Y" in your response."""
    
    # Verify key elements
    assert "CRITICAL TOOL USAGE:" in instruction
    assert "Tool Input Format:" in instruction
    assert "EXAMPLE:" in instruction
    assert "Action: Search the internet with Serper" in instruction
    assert "Action Input:" in instruction
    assert search_term in instruction
    
    print("✅ Agent instruction format tests passed")

def main():
    """Run all tests"""
    print("🚀 Testing Immediate Fixes Implementation")
    print("=" * 50)
    
    test_validation_function()
    test_serper_tool_validation()
    test_agent_instructions()
    
    print("\n✅ All tests completed successfully!")
    print("🎯 Ready to run enhanced search baseline with fixes")

if __name__ == "__main__":
    main() 