#!/usr/bin/env python3

import os
from typing import Any, Optional, Type, Dict, List
from dotenv import load_dotenv
from crewai.tools import BaseTool, EnvVar
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr

load_dotenv()

try:
    from firecrawl import FirecrawlApp
    FIRECRAWL_AVAILABLE = True
except ImportError:
    FIRECRAWL_AVAILABLE = False


class FixedFirecrawlScrapeWebsiteToolSchema(BaseModel):
    url: str = Field(description="Website URL")


class FixedFirecrawlScrapeWebsiteTool(BaseTool):
    """
    Fixed tool for scraping webpages using Firecrawl v1 API.
    """

    model_config = ConfigDict(
        arbitrary_types_allowed=True, validate_assignment=True, frozen=False
    )
    name: str = "Fixed Firecrawl web scrape tool"
    description: str = "Scrape webpages using Firecrawl v1 API and return the contents"
    args_schema: Type[BaseModel] = FixedFirecrawlScrapeWebsiteToolSchema
    api_key: Optional[str] = None
    
    # Updated config for v1 API
    config: Dict[str, Any] = Field(
        default_factory=lambda: {
            "formats": ["markdown"],
            "onlyMainContent": True,
            "includeTags": [],
            "excludeTags": [],
            "headers": {},
            "waitFor": 2000,
        }
    )

    _firecrawl: Optional["FirecrawlApp"] = PrivateAttr(None)
    package_dependencies: List[str] = ["firecrawl-py"]
    env_vars: List[EnvVar] = [
        EnvVar(name="FIRECRAWL_API_KEY", description="API key for Firecrawl services", required=True),
    ]

    def __init__(self, api_key: Optional[str] = None, **kwargs):
        super().__init__(**kwargs)
        self.api_key = api_key or os.getenv("FIRECRAWL_API_KEY")
        
        try:
            from firecrawl import FirecrawlApp
            self._firecrawl = FirecrawlApp(api_key=self.api_key)
        except ImportError:
            raise ImportError("`firecrawl-py` package not found, please install it")

    def _run(self, url: str):
        if not self._firecrawl:
            raise RuntimeError("FirecrawlApp not properly initialized")

        try:
            # Fixed: Use the correct v1 API format
            # The config should be passed directly, not as 'params'
            result = self._firecrawl.scrape_url(url, **self.config)
            return result
        except Exception as e:
            # If the above fails, try the old format as fallback
            try:
                result = self._firecrawl.scrape_url(url)
                return result
            except Exception as e2:
                raise RuntimeError(f"Firecrawl scrape failed: {e2}")


def test_fixed_firecrawl():
    print("🔍 Testing Fixed Firecrawl Tool")
    print("=" * 40)
    
    # Test 1: Check environment variables
    print("1. Checking environment variables...")
    firecrawl_key = os.getenv("FIRECRAWL_API_KEY")
    if firecrawl_key:
        print(f"   ✅ FIRECRAWL_API_KEY found: {firecrawl_key[:10]}...")
    else:
        print("   ❌ FIRECRAWL_API_KEY not found")
        return False
    
    # Test 2: Test tool initialization
    print("\n2. Testing fixed tool initialization...")
    try:
        firecrawl_tool = FixedFirecrawlScrapeWebsiteTool(
            config={
                "formats": ["markdown"],
                "onlyMainContent": True,
                "waitFor": 2000,
            }
        )
        print("   ✅ FixedFirecrawlScrapeWebsiteTool initialized successfully")
    except Exception as e:
        print(f"   ❌ Initialization error: {e}")
        return False
    
    # Test 3: Test simple scrape
    print("\n3. Testing simple scrape...")
    try:
        result = firecrawl_tool._run("https://example.com")
        print("   ✅ Scrape test completed")
        print(f"   📄 Result length: {len(str(result))} characters")
        return True
    except Exception as e:
        print(f"   ❌ Scrape test failed: {e}")
        print(f"   🔍 Error type: {type(e).__name__}")
        return False


if __name__ == "__main__":
    success = test_fixed_firecrawl()
    if success:
        print("\n✅ Fixed Firecrawl tool is working correctly!")
    else:
        print("\n❌ Fixed Firecrawl tool still has issues.")
        exit(1) 