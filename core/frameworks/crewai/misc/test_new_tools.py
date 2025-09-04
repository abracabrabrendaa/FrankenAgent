#!/usr/bin/env python3

"""
Test script for the copied Serper.dev and ScrapeGraphAI tools
"""

import os
from dotenv import load_dotenv
from crew_core.serper_tool import SerperDevTool
from crew_core.scrapegraph_tool import ScrapegraphScrapeTool

load_dotenv()

def test_serper_tool():
    """Test Serper.dev tool"""
    print("🔍 Testing Serper.dev Tool")
    print("=" * 40)
    
    if not os.getenv("SERPER_API_KEY"):
        print("❌ SERPER_API_KEY not set, skipping test")
        return False
    
    try:
        serper_tool = SerperDevTool(
            country="ca",  # Canada
            location="Toronto, Ontario, Canada",
            locale="en"
        )
        print("✅ Serper.dev tool created successfully")
        
        # Test with a simple search
        result = serper_tool._run(search_query="AI events Toronto 2025")
        print(f"✅ Serper.dev search successful")
        print(f"   Results found: {len(result.get('organic', []))}")
        
        return True
        
    except Exception as e:
        print(f"❌ Serper.dev test failed: {e}")
        return False

def test_scrapegraph_tool():
    """Test ScrapeGraphAI tool"""
    print("\n🔍 Testing ScrapeGraphAI Tool")
    print("=" * 40)
    
    if not os.getenv("SCRAPEGRAPH_API_KEY"):
        print("❌ SCRAPEGRAPH_API_KEY not set, skipping test")
        return False
    
    try:
        scrapegraph_tool = ScrapegraphScrapeTool()
        print("✅ ScrapeGraphAI tool created successfully")
        
        # Test with a simple URL
        result = scrapegraph_tool._run(website_url="https://example.com")
        print(f"✅ ScrapeGraphAI scraping successful")
        print(f"   Result type: {type(result)}")
        
        return True
        
    except Exception as e:
        print(f"❌ ScrapeGraphAI test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Copied Tools")
    print("=" * 50)
    
    serper_success = test_serper_tool()
    scrapegraph_success = test_scrapegraph_tool()
    
    print("\n" + "=" * 50)
    print("📊 Test Results Summary:")
    print(f"   Serper.dev: {'✅ PASS' if serper_success else '❌ FAIL'}")
    print(f"   ScrapeGraphAI: {'✅ PASS' if scrapegraph_success else '❌ FAIL'}")
    
    if serper_success and scrapegraph_success:
        print("\n🎉 All tools are working correctly!")
        print("   Ready for migration to workflows.")
    else:
        print("\n⚠️  Some tools failed. Please check API keys and dependencies.")

if __name__ == "__main__":
    main() 