#!/usr/bin/env python3

import time
from typing import Dict, Any
from core.tools.plugins.display.streaming_display import get_display

class APITrackerUtility:
    """Utility for tracking API usage without modifying the original tool."""
    
    def __init__(self):
        self.display = get_display()
        self.request_count = 0
        self.last_request_time = 0
        self.rate_limit_delay = 2.0  # 2 seconds between requests
    
    def pre_request(self, search_query: str) -> None:
        """Called before making an API request."""
        # Rate limiting: Ensure minimum delay between requests
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.rate_limit_delay:
            sleep_time = self.rate_limit_delay - time_since_last
            self.display.debug(f"Rate limiting: sleeping for {sleep_time:.1f}s")
            time.sleep(sleep_time)
        
        # Update request tracking
        self.request_count += 1
        self.last_request_time = time.time()
        
        self.display.debug(f"Making Serper API request #{self.request_count}: {search_query}")
    
    def post_request(self, success: bool = True) -> None:
        """Called after making an API request."""
        if success:
            self.display.debug(f"Serper API request #{self.request_count} completed successfully")
        else:
            self.display.debug(f"Serper API request #{self.request_count} failed")
    
    def get_api_usage_stats(self) -> Dict[str, Any]:
        """Get API usage statistics."""
        return {
            "total_requests": self.request_count,
            "last_request_time": self.last_request_time,
            "rate_limit_delay": self.rate_limit_delay
        }
    
    def reset_stats(self) -> None:
        """Reset tracking statistics."""
        self.request_count = 0
        self.last_request_time = 0
        self.display.debug("API tracking statistics reset") 