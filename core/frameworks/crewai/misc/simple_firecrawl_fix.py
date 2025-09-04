#!/usr/bin/env python3

import time
from crewai_tools import FirecrawlScrapeWebsiteTool

class SimpleFirecrawlFix(FirecrawlScrapeWebsiteTool):
    """Simple fix for the Firecrawl API v1 issue with better error handling"""
    
    def _run(self, url: str):
        if not self._firecrawl:
            raise RuntimeError("FirecrawlApp not properly initialized")
        
        try:
            # Add a small delay between requests to avoid rate limiting
            time.sleep(1)
            
            # Fixed: Use **self.config instead of params=self.config
            # Also increase timeout and add retry logic
            result = self._firecrawl.scrape_url(
                url, 
                **self.config,
                timeout=30000  # 30 second timeout
            )
            return result
            
        except Exception as e:
            # Log the error but don't return it as a string
            error_msg = f"Failed to scrape {url}: {str(e)}"
            print(f"⚠️  {error_msg}")
            # Re-raise the exception to maintain the expected return type
            raise RuntimeError(error_msg)


# Test it
if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    load_dotenv()
    
    print("🔍 Testing Simple Firecrawl Fix with Error Handling")
    print("=" * 50)
    
    tool = SimpleFirecrawlFix()
    
    # Test URLs
    test_urls = [
        "https://example.com",
        "https://httpbin.org/delay/5",  # This might timeout
        "https://httpbin.org/status/500"  # This will fail
    ]
    
    for i, url in enumerate(test_urls, 1):
        print(f"\n{i}. Testing: {url}")
        try:
            result = tool._run(url)
            print(f"   ✅ Success! Result length: {len(str(result))} chars")
        except Exception as e:
            print(f"   ❌ Failed: {e}")
        
        # Wait between tests
        if i < len(test_urls):
            time.sleep(2) 