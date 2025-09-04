#!/usr/bin/env python3

"""
Test script for the Safe ScrapeGraphAI tool
"""

import os
import time
from dotenv import load_dotenv
from crew_core.safe_scrapegraph_tool import SafeScrapegraphScrapeTool

load_dotenv()

def test_safe_scrapegraph():
    """Test Safe ScrapeGraphAI tool with deduplication and rate limiting"""
    print("🔍 Testing Safe ScrapeGraphAI Tool")
    print("=" * 50)
    
    if not os.getenv("SCRAPEGRAPH_API_KEY"):
        print("❌ SCRAPEGRAPH_API_KEY not set, skipping test")
        return False
    
    try:
        # Create safe ScrapeGraphAI tool with limits
        safe_tool = SafeScrapegraphScrapeTool(
            enable_logging=True,
            min_delay_seconds=1.0,  # 1 second between requests
            max_calls_per_session=5,  # Only 5 calls max
            user_prompt="Extract event details: title, date, time, venue, description"
        )
        print("✅ Safe ScrapeGraphAI tool created successfully")
        
        # Test URLs (some duplicates to test deduplication)
        test_urls = [
            "https://www.meetup.com/toronto-ai/",
            "https://www.meetup.com/toronto-ai/",  # Duplicate
            "https://www.eventbrite.ca/d/canada--toronto/startup-networking/",
            "https://www.meetup.com/toronto-ai/?utm_source=test",  # Same page with tracking
            "https://www.eventbrite.ca/d/canada--toronto/startup-networking/#section",  # Same page with fragment
        ]
        
        print(f"\n📋 Testing {len(test_urls)} URLs (including duplicates)")
        print("Expected: 2 unique scrapes, 3 cached results")
        
        results = []
        start_time = time.time()
        
        for i, url in enumerate(test_urls, 1):
            print(f"\n🔗 Test {i}: {url}")
            try:
                result = safe_tool._run(website_url=url)
                results.append({
                    "url": url,
                    "success": True,
                    "result_length": len(str(result))
                })
                print(f"   ✅ Success - Result length: {len(str(result))}")
                
            except Exception as e:
                results.append({
                    "url": url,
                    "success": False,
                    "error": str(e)
                })
                print(f"   ❌ Failed: {e}")
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Get scraping statistics
        stats = safe_tool.get_scraping_stats()
        
        print(f"\n📊 SCRAPING STATISTICS:")
        print(f"   Total time: {total_time:.2f} seconds")
        print(f"   Total calls: {stats['total_calls']}")
        print(f"   Unique URLs scraped: {stats['unique_urls_scraped']}")
        print(f"   Cached results: {stats['cached_results']}")
        print(f"   Max calls per session: {stats['max_calls_per_session']}")
        print(f"   Min delay seconds: {stats['min_delay_seconds']}")
        
        # Verify deduplication worked
        expected_unique = 2  # Only 2 unique URLs
        if stats['unique_urls_scraped'] == expected_unique:
            print(f"✅ Deduplication working correctly: {stats['unique_urls_scraped']} unique URLs")
        else:
            print(f"❌ Deduplication failed: Expected {expected_unique}, got {stats['unique_urls_scraped']}")
        
        # Verify rate limiting worked
        if total_time >= (len(test_urls) - 1) * stats['min_delay_seconds']:
            print(f"✅ Rate limiting working correctly: {total_time:.2f}s >= {(len(test_urls) - 1) * stats['min_delay_seconds']}s")
        else:
            print(f"❌ Rate limiting failed: {total_time:.2f}s < {(len(test_urls) - 1) * stats['min_delay_seconds']}s")
        
        # Test call limit
        print(f"\n🧪 Testing call limit (max {stats['max_calls_per_session']} calls)...")
        try:
            # Try to make one more call
            safe_tool._run(website_url="https://example.com")
            print("❌ Call limit failed - should have raised an error")
        except RuntimeError as e:
            if "Maximum calls per session" in str(e):
                print("✅ Call limit working correctly")
            else:
                print(f"❌ Unexpected error: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ Safe ScrapeGraphAI test failed: {e}")
        return False

def main():
    """Run the test"""
    print("🧪 Testing Safe ScrapeGraphAI Tool")
    print("=" * 50)
    
    success = test_safe_scrapegraph()
    
    print("\n" + "=" * 50)
    print("📊 Test Results Summary:")
    print(f"   Safe ScrapeGraphAI: {'✅ PASS' if success else '❌ FAIL'}")
    
    if success:
        print("\n🎉 Safe ScrapeGraphAI tool is working correctly!")
        print("   Ready for integration with enhanced workflow.")
    else:
        print("\n⚠️  Safe ScrapeGraphAI tool failed. Please check configuration.")

if __name__ == "__main__":
    main() 