#!/usr/bin/env python3

import os
from dotenv import load_dotenv

load_dotenv()

def test_firecrawl_setup():
    print("🔍 Testing Firecrawl Setup")
    print("=" * 40)
    
    # Test 1: Check environment variables
    print("1. Checking environment variables...")
    firecrawl_key = os.getenv("FIRECRAWL_API_KEY")
    if firecrawl_key:
        print(f"   ✅ FIRECRAWL_API_KEY found: {firecrawl_key[:10]}...")
    else:
        print("   ❌ FIRECRAWL_API_KEY not found")
        return False
    
    # Test 2: Check CrewAI tools import
    print("\n2. Testing CrewAI tools import...")
    try:
        from crewai_tools import FirecrawlScrapeWebsiteTool
        print("   ✅ FirecrawlScrapeWebsiteTool imported successfully")
    except ImportError as e:
        print(f"   ❌ Import error: {e}")
        return False
    
    # Test 3: Test tool initialization
    print("\n3. Testing tool initialization...")
    try:
        firecrawl_tool = FirecrawlScrapeWebsiteTool(
            config={
                "formats": ["markdown"],
                "onlyMainContent": True,
                "waitFor": 2000,
            }
        )
        print("   ✅ FirecrawlScrapeWebsiteTool initialized successfully")
    except Exception as e:
        print(f"   ❌ Initialization error: {e}")
        return False
    
    # Test 4: Test simple scrape (if possible)
    print("\n4. Testing simple scrape...")
    try:
        # Test with a simple, reliable URL
        result = firecrawl_tool._run("https://example.com")
        print("   ✅ Scrape test completed")
        print(f"   📄 Result length: {len(str(result))} characters")
    except Exception as e:
        print(f"   ❌ Scrape test failed: {e}")
        print(f"   🔍 Error type: {type(e).__name__}")
        return False
    
    print("\n✅ All tests passed! Firecrawl is working correctly.")
    return True

if __name__ == "__main__":
    success = test_firecrawl_setup()
    if not success:
        print("\n❌ Firecrawl setup failed. Please check the errors above.")
        exit(1) 