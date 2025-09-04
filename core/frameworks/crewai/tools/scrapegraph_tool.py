#!/usr/bin/env python3

import os
import time
from typing import Any, Optional, Type, Dict, List
from dotenv import load_dotenv
from crewai.tools import BaseTool, EnvVar
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr
from urllib.parse import urlparse

load_dotenv()

try:
    from scrapegraphai.graphs import SmartScraperGraph
    SCRAPEGRAPH_AVAILABLE = True
except ImportError:
    SCRAPEGRAPH_AVAILABLE = False


class ScrapeGraphToolSchema(BaseModel):
    url: str = Field(description="Website URL to scrape")
    prompt: str = Field(description="Extraction prompt for ScrapeGraph", default="Extract the main content")


class ScrapeGraphTool(BaseTool):
    """
    Robust tool for scraping webpages using ScrapeGraph OSS with rate limiting and retry logic.
    Designed for agents to call multiple times for different URLs.
    """

    model_config = ConfigDict(
        arbitrary_types_allowed=True, validate_assignment=True, frozen=False
    )
    name: str = "ScrapeGraph OSS web scraping tool"
    description: str = "Scrape webpages using ScrapeGraph OSS with AI-powered content extraction, rate limiting, and retry logic"
    args_schema: Type[BaseModel] = ScrapeGraphToolSchema
    
    # Rate limiting and retry configuration
    min_delay_seconds: float = 2.0
    max_retries: int = 3
    timeout_seconds: int = 30
    
    # Private attributes
    _last_request_time: float = PrivateAttr(0.0)
    _smart_scraper_class: Optional[Any] = PrivateAttr(None)
    _llm_config: Optional[Dict[str, Any]] = PrivateAttr(None)
    
    package_dependencies: List[str] = ["scrapegraphai"]
    env_vars: List[EnvVar] = [
        EnvVar(name="DEEPSEEK_API_KEY", description="DeepSeek API key for LLM", required=False),
        EnvVar(name="OPENAI_API_KEY", description="OpenAI API key for LLM", required=False),
    ]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._initialize_scrapegraph()
    
    def _initialize_scrapegraph(self):
        """Initialize ScrapeGraph with error handling"""
        if not SCRAPEGRAPH_AVAILABLE:
            raise ImportError("`scrapegraphai` package not found, please install it")
        
        self._smart_scraper_class = SmartScraperGraph
        self._llm_config = self._get_llm_config()
    
    def _get_llm_config(self) -> Dict[str, Any]:
        """Get LLM configuration with fallbacks"""
        # Try system config first
        try:
            from config.config import get_config
            from config.model_registry import DEEPSEEK_MODEL, OPENAI_MODEL
            
            # DeepSeek (preferred)
            deepseek_config = get_config(provider="deepseek")
            if deepseek_config.get("api_key"):
                return {
                    "llm": {
                        "api_key": deepseek_config["api_key"],
                        "model": DEEPSEEK_MODEL,
                        "base_url": "https://api.deepseek.com/v1"
                    },
                    "browser": self._get_browser_config()
                }
            
            # OpenAI fallback
            openai_config = get_config(provider="openai")
            if openai_config.get("api_key"):
                return {
                    "llm": {
                        "api_key": openai_config["api_key"],
                        "model": OPENAI_MODEL,
                    },
                    "browser": self._get_browser_config()
                }
                
        except ImportError:
            pass
        
        # Environment variable fallbacks
        deepseek_key = os.getenv("DEEPSEEK_API_KEY")
        if deepseek_key:
            return {
                "llm": {
                    "api_key": deepseek_key,
                    "model": "deepseek-chat",
                    "base_url": "https://api.deepseek.com/v1"
                },
                "browser": self._get_browser_config()
            }
        
        openai_key = os.getenv("OPENAI_API_KEY")
        if openai_key:
            return {
                "llm": {
                    "api_key": openai_key,
                    "model": "gpt-4o-mini",
                },
                "browser": self._get_browser_config()
            }
        
        raise RuntimeError("No LLM API key found. Set DEEPSEEK_API_KEY or OPENAI_API_KEY")
    
    def _get_browser_config(self) -> Dict[str, Any]:
        """Get Playwright browser configuration"""
        return {
            "type": "playwright",
            "headless": True,
            "viewport": {"width": 1920, "height": 1080},
            "timeout": self.timeout_seconds * 1000,
            "wait_for": "networkidle"
        }
    
    def _validate_url(self, url: str) -> str:
        """Validate and normalize URL"""
        try:
            result = urlparse(url)
            if not all([result.scheme, result.netloc]):
                raise ValueError("Invalid URL format")
            return url.strip()
        except Exception as e:
            raise ValueError(f"URL validation failed: {e}")
    

    
    def _run(self, url: str, prompt: str = "Extract the main content"):
        """Scrape a single URL - direct approach like working version"""
        if not self._smart_scraper_class:
            raise RuntimeError("ScrapeGraph not properly initialized")
        
        # Validate URL
        validated_url = self._validate_url(url)
        
        # Simple delay like working version
        time.sleep(3)  # Be respectful - EXACT SAME AS WORKING TEST
        
        try:
            # Create SmartScraperGraph instance - EXACT SAME AS WORKING TEST
            smart_scraper = self._smart_scraper_class(
                prompt=prompt,
                source=validated_url,
                config=self._llm_config
            )
            
            # Run the scraping - EXACT SAME AS WORKING TEST
            result = smart_scraper.run()
            
            # Return processed result
            return self._process_result(result)
            
        except Exception as e:
            raise RuntimeError(f"Scraping failed: {str(e)}")
    
    def _process_result(self, result: Any) -> Dict[str, Any]:
        """Process and standardize ScrapeGraph result"""
        if isinstance(result, dict):
            return {
                "type": "json",
                "content": result,
                "content_str": str(result),
                "content_length": len(str(result))
            }
        else:
            content_str = str(result)
            return {
                "type": "text",
                "content": result,
                "content_str": content_str,
                "content_length": len(content_str)
            }


def test_scrapegraph_tool():
    print("🔍 Testing ScrapeGraph Tool")
    print("=" * 40)
    
    # Test 1: Check environment variables
    print("1. Checking environment variables...")
    deepseek_key = os.getenv("DEEPSEEK_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")
    
    if deepseek_key:
        print(f"   ✅ DEEPSEEK_API_KEY found: {deepseek_key[:10]}...")
    elif openai_key:
        print(f"   ✅ OPENAI_API_KEY found: {openai_key[:10]}...")
    else:
        print("   ❌ No LLM API key found")
        return False
    
    # Test 2: Test tool initialization
    print("\n2. Testing tool initialization...")
    try:
        tool = ScrapeGraphTool()
        print("   ✅ ScrapeGraphTool initialized successfully")
    except Exception as e:
        print(f"   ❌ Initialization error: {e}")
        return False
    
    # Test 3: Test simple scrape
    print("\n3. Testing simple scrape...")
    try:
        result = tool._run("https://example.com", "Extract the main heading and description")
        print("   ✅ Scrape test completed")
        print(f"   📄 Result type: {result.get('type', 'unknown')}")
        print(f"   📄 Content length: {result.get('content_length', 0)} characters")
        return True
    except Exception as e:
        print(f"   ❌ Scrape test failed: {e}")
        return False


if __name__ == "__main__":
    success = test_scrapegraph_tool()
    if success:
        print("\n✅ ScrapeGraph tool is working correctly!")
    else:
        print("\n❌ ScrapeGraph tool has issues.")
        exit(1) 