#!/usr/bin/env python3

import time
import random
from crewai_tools import FirecrawlScrapeWebsiteTool

class RobustFirecrawlTool(FirecrawlScrapeWebsiteTool):
    """Robust Firecrawl tool with better error handling and retry logic"""
    
    def run(self, url: str):
        if not self._firecrawl:
            raise RuntimeError("FirecrawlApp not properly initialized")
        
        # Add random delay to avoid rate limiting
        time.sleep(random.uniform(1, 3))
        
        # Try multiple times with different configurations
        for attempt in range(3):
            try:
                if attempt == 0:
                    # First attempt: Full scraping with longer timeout
                    config = {
                        **self.config,
                        "timeout": 45000,  # 45 seconds
                        "waitFor": 3000,   # Wait 3 seconds for JS
                    }
                elif attempt == 1:
                    # Second attempt: Faster scraping with less waiting
                    config = {
                        **self.config,
                        "timeout": 20000,  # 20 seconds
                        "waitFor": 1000,   # Wait 1 second for JS
                        "onlyMainContent": True,
                    }
                else:
                    # Third attempt: Minimal scraping
                    config = {
                        "formats": ["markdown"],
                        "onlyMainContent": True,
                        "timeout": 15000,  # 15 seconds
                        "waitFor": 0,      # No wait
                    }
                
                print(f"🔄 Attempt {attempt + 1} for {url}")
                result = self._firecrawl.scrape_url(url, **config)
                print(f"✅ Success on attempt {attempt + 1}")
                return result
                
            except Exception as e:
                error_msg = f"Attempt {attempt + 1} failed for {url}: {str(e)}"
                print(f"⚠️  {error_msg}")
                
                if attempt < 2:  # Not the last attempt
                    wait_time = (attempt + 1) * 2  # Progressive backoff
                    print(f"⏳ Waiting {wait_time} seconds before retry...")
                    time.sleep(wait_time)
                else:
                    # All attempts failed, return a structured error response
                    print(f"❌ All attempts failed for {url}")
                    # Return a minimal result instead of raising an exception
                    return f"SCRAPING_FAILED: {url} - {str(e)}"


# Test it
if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    load_dotenv()
    
    print("🔍 Testing Robust Firecrawl Tool")
    print("=" * 40)
    
    tool = RobustFirecrawlTool()
    
    # Test URLs - mix of easy and challenging ones
    test_urls = [
        "https://example.com",  # Should work
        "https://httpbin.org/delay/3",  # Might timeout
        "https://httpbin.org/status/500",  # Will fail
    ]
    
    for i, url in enumerate(test_urls, 1):
        print(f"\n{i}. Testing: {url}")
        try:
            result = tool._run(url)
            if isinstance(result, str) and result.startswith("SCRAPING_FAILED:"):
                print(f"   ❌ {result}")
            else:
                print(f"   ✅ Success! Result length: {len(str(result))} chars")
        except Exception as e:
            print(f"   ❌ Unexpected error: {e}")
        
        # Wait between tests
        if i < len(test_urls):
            time.sleep(3) 