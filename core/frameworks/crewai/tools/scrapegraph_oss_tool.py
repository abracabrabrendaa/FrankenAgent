#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ScrapeGraph OSS Utility - Safe, Standalone Web Scraping Tool
Combines best practices for error handling, rate limiting, and OSS usage.
"""

import json
import time
import os
import re
from typing import Dict, List, Any, Optional
from urllib.parse import urlparse

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

class ScrapeGraphError(Exception):
    """Base exception for ScrapeGraph errors"""
    pass

class RateLimitError(ScrapeGraphError):
    """Raised when rate limits are exceeded"""
    pass

class ScrapeGraphUtils:
    """
    Safe, standalone ScrapeGraph OSS utility with rate limiting and error handling.
    
    Features:
    - OSS ScrapeGraph with Playwright
    - Rate limiting (configurable delays)
    - Retry logic with exponential backoff
    - URL validation and normalization
    - Comprehensive error handling
    - LLM configuration management
    """
    
    def __init__(
        self,
        min_delay_seconds: float = 2.0,
        max_retries: int = 3,
        timeout_seconds: int = 30,
        max_calls_per_session: int = 50
    ):
        self.min_delay_seconds = min_delay_seconds
        self.max_retries = max_retries
        self.timeout_seconds = timeout_seconds
        self.max_calls_per_session = max_calls_per_session
        
        # Session tracking
        self._call_count = 0
        self._last_request_time = 0
        self._scraped_urls = {}  # Simple cache
        
        # Initialize ScrapeGraph
        self.SmartScraperGraph: Optional[Any] = self._import_scrapegraph()
        self.llm_config = self._get_llm_config()
        
        if not self.SmartScraperGraph:
            raise ScrapeGraphError("Failed to import ScrapeGraph OSS library")
    
    def _import_scrapegraph(self) -> Optional[Any]:
        """Import ScrapeGraph OSS with error handling"""
        try:
            from scrapegraphai.graphs import SmartScraperGraph
            print("✅ ScrapeGraph OSS imported successfully")
            return SmartScraperGraph
        except ImportError as e:
            print(f"❌ ScrapeGraph OSS import failed: {e}")
            print("Please install: pip install scrapegraphai")
            return None
    
    def _get_llm_config(self) -> Dict[str, Any]:
        """Get LLM configuration with fallbacks - optimized for speed"""
        
        # Try system config first
        try:
            from config.config import get_config
            from config.model_registry import DEEPSEEK_MODEL, OPENAI_MODEL
            
            # OpenAI 4o Mini (fastest, preferred for scraping)
            openai_config = get_config(provider="openai")
            if openai_config.get("api_key"):
                print("✅ Using OpenAI 4o Mini LLM (system config) - optimized for speed")
                return {
                    "llm": {
                        "api_key": openai_config["api_key"],
                        "model": "gpt-4o-mini",  # Fastest OpenAI model
                    },
                    "browser": self._get_browser_config()
                }
            
            # DeepSeek fallback
            deepseek_config = get_config(provider="deepseek")
            if deepseek_config.get("api_key"):
                print("✅ Using DeepSeek LLM (system config)")
                return {
                    "llm": {
                        "api_key": deepseek_config["api_key"],
                        "model": DEEPSEEK_MODEL,
                        "base_url": "https://api.deepseek.com/v1"
                    },
                    "browser": self._get_browser_config()
                }
                
        except ImportError:
            print("⚠️ System config not available, using env vars")
        
        # Environment variable fallbacks - prioritize speed
        openai_key = os.getenv("OPENAI_API_KEY")
        if openai_key:
            print("✅ Using OpenAI 4o Mini LLM (env var) - optimized for speed")
            return {
                "llm": {
                    "api_key": openai_key,
                    "model": "gpt-4o-mini",  # Fastest OpenAI model
                },
                "browser": self._get_browser_config()
            }
        
        # Anthropic Claude Sonnet 3.7 (alternative fast option)
        anthropic_key = os.getenv("ANTHROPIC_API_KEY")
        if anthropic_key:
            print("✅ Using Claude Sonnet 3.7 LLM (env var) - fast alternative")
            return {
                "llm": {
                    "api_key": anthropic_key,
                    "model": "claude-3-5-sonnet-20241022",  # Fast Claude model
                },
                "browser": self._get_browser_config()
            }
        
        deepseek_key = os.getenv("DEEPSEEK_API_KEY")
        if deepseek_key:
            print("✅ Using DeepSeek LLM (env var) - fallback option")
            return {
                "llm": {
                    "api_key": deepseek_key,
                    "model": "deepseek-chat",
                    "base_url": "https://api.deepseek.com/v1"
                },
                "browser": self._get_browser_config()
            }
        
        print("❌ No LLM API key found")
        return {"browser": self._get_browser_config()}
    
    def _get_browser_config(self) -> Dict[str, Any]:
        """Get Playwright browser configuration"""
        return {
            "type": "playwright",
            "headless": True,
            "stealth": True,  # Enable stealth mode
            "viewport": {"width": 1920, "height": 1080},
            "timeout": self.timeout_seconds * 1000,  # Convert to milliseconds
            "wait_for": "networkidle",
            "custom_setup": "await page.evaluate('window.scrollTo(0, document.body.scrollHeight)'); await page.wait_for_timeout(3000);"  # Simulate scroll
        }
    
    def _validate_url(self, url: str) -> str:
        """Validate and normalize URL"""
        try:
            result = urlparse(url)
            if not all([result.scheme, result.netloc]):
                raise ValueError("Invalid URL format")
            
            # Normalize URL (remove tracking params, fragments)
            normalized = url.split('?')[0].split('#')[0].rstrip('/').lower()
            return normalized
            
        except Exception as e:
            raise ScrapeGraphError(f"URL validation failed: {e}")
    
    def _check_rate_limit(self):
        """Enforce rate limiting"""
        current_time = time.time()
        time_since_last = current_time - self._last_request_time
        
        if time_since_last < self.min_delay_seconds:
            sleep_time = self.min_delay_seconds - time_since_last
            time.sleep(sleep_time)
        
        self._last_request_time = time.time()
    
    def _check_session_limits(self):
        """Check session call limits"""
        if self._call_count >= self.max_calls_per_session:
            raise RateLimitError(f"Session limit exceeded: {self.max_calls_per_session} calls")
    
    def scrape_url(
        self, 
        url: str, 
        prompt: str,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """
        Scrape a single URL with retry logic and error handling.
        
        Args:
            url: URL to scrape
            prompt: Extraction prompt for ScrapeGraph
            use_cache: Whether to use cached results
            
        Returns:
            Dict with scraping results and metadata
        """
        
        # Validate and normalize URL
        normalized_url = self._validate_url(url)
        
        # Check cache
        if use_cache and normalized_url in self._scraped_urls:
            return {
                "url": url,
                "success": True,
                "cached": True,
                "data": self._scraped_urls[normalized_url],
                "error": None
            }
        
        # Check limits
        self._check_rate_limit()
        self._check_session_limits()
        
        # Increment call counter
        self._call_count += 1
        
        # Retry logic with exponential backoff
        for attempt in range(self.max_retries + 1):
            try:
                print(f"🔄 Scraping {url} (attempt {attempt + 1}/{self.max_retries + 1})")
                
                # Create ScrapeGraph instance
                if self.SmartScraperGraph is None:
                    raise ScrapeGraphError("SmartScraperGraph not available")
                
                # Type assertion to help linter understand this is not None
                smart_scraper_class = self.SmartScraperGraph  
                smart_scraper = smart_scraper_class(
                    prompt=prompt,
                    source=url,
                    config=self.llm_config
                )
                
                # Run scraping
                result = smart_scraper.run()  # type: ignore
                
                # Process result
                processed_result = self._process_result(result)
                
                # Cache successful result
                if use_cache:
                    self._scraped_urls[normalized_url] = processed_result
                
                return {
                    "url": url,
                    "success": True,
                    "cached": False,
                    "data": processed_result,
                    "error": None,
                    "attempts": attempt + 1
                }
                
            except Exception as e:
                error_msg = str(e)
                print(f"❌ Attempt {attempt + 1} failed: {error_msg}")
                
                # Don't retry on certain errors
                if "rate limit" in error_msg.lower():
                    raise RateLimitError(f"Rate limit exceeded: {error_msg}")
                
                if attempt == self.max_retries:
                    return {
                        "url": url,
                        "success": False,
                        "cached": False,
                        "data": None,
                        "error": error_msg,
                        "attempts": attempt + 1
                    }
                
                # Exponential backoff
                if attempt < self.max_retries:
                    backoff_time = (2 ** attempt) * self.min_delay_seconds
                    print(f"⏳ Retrying in {backoff_time:.1f} seconds...")
                    time.sleep(backoff_time)
        
        # This should never be reached, but linter requires it
        return {
            "url": url,
            "success": False,
            "cached": False,
            "data": None,
            "error": "Max retries exceeded",
            "attempts": self.max_retries + 1
        }
    
    def scrape_multiple_urls(
        self, 
        urls: List[Dict[str, str]],
        use_cache: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Scrape multiple URLs with rate limiting.
        
        Args:
            urls: List of dicts with 'url' and 'prompt' keys
            use_cache: Whether to use cached results
            
        Returns:
            List of scraping results
        """
        results = []
        
        print(f"🚀 Starting batch scrape of {len(urls)} URLs")
        print(f"📊 Session limits: {self.max_calls_per_session} calls max")
        print(f"⏱️  Rate limit: {self.min_delay_seconds}s between requests")
        print()
        
        for i, url_data in enumerate(urls, 1):
            url = url_data.get('url', '')
            prompt = url_data.get('prompt', 'Extract the main content')
            
            if not url:
                print(f"⚠️  [{i}/{len(urls)}] Skipping empty URL")
                continue
            
            print(f"📄 [{i}/{len(urls)}] Scraping: {url[:60]}...")
            
            try:
                result = self.scrape_url(url, prompt, use_cache)
                results.append(result)
                
                if result['success']:
                    print(f"   ✅ Success (attempts: {result.get('attempts', 1)})")
                else:
                    print(f"   ❌ Failed: {result.get('error', 'Unknown error')}")
                    
            except RateLimitError as e:
                print(f"   🛑 Rate limit exceeded: {e}")
                break
            except Exception as e:
                print(f"   💥 Unexpected error: {e}")
                results.append({
                    "url": url,
                    "success": False,
                    "cached": False,
                    "data": None,
                    "error": str(e),
                    "attempts": 0
                })
            
            print()
        
        return results
    
    def _process_result(self, result: Any) -> Dict[str, Any]:
        """Process and standardize ScrapeGraph result"""
        if isinstance(result, dict):
            return {
                "type": "json",
                "content": result,
                "content_str": json.dumps(result, indent=2),
                "content_length": len(json.dumps(result))
            }
        else:
            content_str = str(result)
            return {
                "type": "text",
                "content": result,
                "content_str": content_str,
                "content_length": len(content_str)
            }
    
    def get_stats(self) -> Dict[str, Any]:
        """Get scraping session statistics"""
        return {
            "total_calls": self._call_count,
            "cached_results": len(self._scraped_urls),
            "max_calls_per_session": self.max_calls_per_session,
            "min_delay_seconds": self.min_delay_seconds,
            "max_retries": self.max_retries,
            "timeout_seconds": self.timeout_seconds
        }
    
    def clear_cache(self):
        """Clear the URL cache"""
        self._scraped_urls.clear()
        print("🗑️  Cache cleared")

# Convenience function for quick scraping
def quick_scrape(url: str, prompt: str = "Extract the main content") -> Dict[str, Any]:
    """Quick scraping function for single URLs"""
    scraper = ScrapeGraphUtils()
    return scraper.scrape_url(url, prompt) 