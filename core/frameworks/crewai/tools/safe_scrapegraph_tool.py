#!/usr/bin/env python3

import os
import time
from typing import TYPE_CHECKING, Any, Optional, Type, List, Dict
from urllib.parse import urlparse
from collections import defaultdict

from crewai.tools import BaseTool, EnvVar
from pydantic import BaseModel, ConfigDict, Field, field_validator
from core.tools.logging.debug import debug

# Type checking import
if TYPE_CHECKING:
    from scrapegraph_py import Client


class ScrapegraphError(Exception):
    """Base exception for Scrapegraph-related errors"""


class RateLimitError(ScrapegraphError):
    """Raised when API rate limits are exceeded"""


class SafeScrapegraphScrapeToolSchema(BaseModel):
    """Input for SafeScrapegraphScrapeTool."""

    website_url: str = Field(..., description="Mandatory website url to scrape")
    user_prompt: str = Field(
        default="Extract the main content of the webpage",
        description="Prompt to guide the extraction of content",
    )

    @field_validator("website_url")
    def validate_url(cls, v):
        """Validate URL format"""
        try:
            result = urlparse(v)
            if not all([result.scheme, result.netloc]):
                raise ValueError
            return v
        except Exception:
            raise ValueError(
                "Invalid URL format. URL must include scheme (http/https) and domain"
            )


class SafeScrapegraphScrapeTool(BaseTool):
    """
    A safe wrapper for Scrapegraph AI that prevents duplicate scraping and implements rate limiting.
    
    Features:
    - URL deduplication: Never scrape the same URL twice
    - Rate limiting: Minimum delay between requests
    - Call tracking: Monitor API usage
    - Error handling: Graceful failure handling
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str = "Safe Scrapegraph website scraper"
    description: str = (
        "A safe tool that uses Scrapegraph AI to intelligently scrape website content with deduplication and rate limiting."
    )
    args_schema: Type[BaseModel] = SafeScrapegraphScrapeToolSchema
    website_url: Optional[str] = None
    user_prompt: Optional[str] = None
    api_key: Optional[str] = None
    enable_logging: bool = False
    _client: Optional["Client"] = None
    package_dependencies: List[str] = ["scrapegraph-py"]
    env_vars: List[EnvVar] = [
        EnvVar(name="SCRAPEGRAPH_API_KEY", description="API key for Scrapegraph AI services", required=False),
    ]
    
    # Deduplication and rate limiting
    _scraped_urls: Dict[str, Any] = {}
    _last_request_time: float = 0
    _min_delay_seconds: float = 1.0  # Minimum 1 second between requests
    _max_calls_per_session: int = 20  # Maximum calls per workflow run
    _call_count: int = 0

    def __init__(
        self,
        website_url: Optional[str] = None,
        user_prompt: Optional[str] = None,
        api_key: Optional[str] = None,
        enable_logging: bool = False,
        min_delay_seconds: float = 1.0,
        max_calls_per_session: int = 20,
        **kwargs,
    ):
        super().__init__(**kwargs)
        try:
            from scrapegraph_py import Client

        except ImportError:
            import click

            if click.confirm(
                "You are missing the 'scrapegraph-py' package. Would you like to install it?"
            ):
                import subprocess

                subprocess.run(["uv", "add", "scrapegraph-py"], check=True)
                from scrapegraph_py import Client

            else:
                raise ImportError(
                    "`scrapegraph-py` package not found, please run `uv add scrapegraph-py`"
                )

        self.api_key = api_key or os.getenv("SCRAPEGRAPH_API_KEY")
        
        if not self.api_key:
            raise ValueError("Scrapegraph API key is required")
            
        self._client = Client(api_key=self.api_key)
        self.enable_logging = enable_logging
        self._min_delay_seconds = min_delay_seconds
        self._max_calls_per_session = max_calls_per_session

        if website_url is not None:
            self._validate_url(website_url)
            self.website_url = website_url
            self.description = f"A safe tool that uses Scrapegraph AI to intelligently scrape {website_url}'s content."

        if user_prompt is not None:
            self.user_prompt = user_prompt

    @staticmethod
    def _validate_url(url: str) -> None:
        """Validate URL format"""
        try:
            result = urlparse(url)
            if not all([result.scheme, result.netloc]):
                raise ValueError
        except Exception:
            raise ValueError(
                "Invalid URL format. URL must include scheme (http/https) and domain"
            )

    def _normalize_url(self, url: str) -> str:
        """Normalize URL to prevent duplicate scraping of same page"""
        # Remove common tracking parameters
        url = url.split('?')[0]  # Remove query parameters
        url = url.split('#')[0]  # Remove fragments
        url = url.rstrip('/')    # Remove trailing slash
        return url.lower()

    def _check_rate_limit(self):
        """Check and enforce rate limiting"""
        current_time = time.time()
        time_since_last = current_time - self._last_request_time
        
        if time_since_last < self._min_delay_seconds:
            sleep_time = self._min_delay_seconds - time_since_last
            time.sleep(sleep_time)
        
        self._last_request_time = time.time()

    def _check_call_limit(self):
        """Check if we've exceeded the maximum calls per session"""
        if self._call_count >= self._max_calls_per_session:
            raise RuntimeError(f"Maximum calls per session ({self._max_calls_per_session}) exceeded. Please reduce the number of URLs to scrape.")

    def _handle_api_response(self, response: dict) -> str:
        """Handle and validate API response"""
        if not response:
            raise RuntimeError("Empty response from Scrapegraph API")

        if "error" in response:
            error_msg = response.get("error", {}).get("message", "Unknown error")
            if "rate limit" in error_msg.lower():
                raise RateLimitError(f"Rate limit exceeded: {error_msg}")
            raise RuntimeError(f"API error: {error_msg}")

        if "result" not in response:
            raise RuntimeError("Invalid response format from Scrapegraph API")

        return response["result"]

    def get_scraping_stats(self) -> Dict[str, Any]:
        """Get scraping statistics"""
        return {
            "total_calls": self._call_count,
            "unique_urls_scraped": len(self._scraped_urls),
            "cached_results": len(self._scraped_urls),
            "max_calls_per_session": self._max_calls_per_session,
            "min_delay_seconds": self._min_delay_seconds
        }

    def _run(
        self,
        **kwargs: Any,
    ) -> Any:
        website_url = kwargs.get("website_url", self.website_url)
        user_prompt = (
            kwargs.get("user_prompt", self.user_prompt)
            or "Extract the main content of the webpage"
        )

        if not website_url:
            raise ValueError("website_url is required")

        # Validate URL format
        self._validate_url(website_url)
        
        # Normalize URL for deduplication
        normalized_url = self._normalize_url(website_url)
        
        # Check if we've already scraped this URL
        if normalized_url in self._scraped_urls:
            # [migrated] removed get_display() - use logger.emit instead
            if self.enable_logging:
                debug.log(f"URL already scraped, returning cached result: {normalized_url}", category="tool")
            return self._scraped_urls[normalized_url]
        
        # Check rate limiting and call limits
        self._check_rate_limit()
        self._check_call_limit()
        
        # Use project's logging system
        # [migrated] removed get_display() - use logger.emit instead
        if self.enable_logging:
            debug.log(f"Scraping URL: {website_url}", category="tool")
            debug.log(f"Call count: {self._call_count + 1}/{self._max_calls_per_session}", category="tool")
            
        try:
            # Increment call counter
            self._call_count += 1
            
            # Make the SmartScraper request
            response = self._client.smartscraper(
                website_url=website_url,
                user_prompt=user_prompt,
            )

            # Cache the result
            self._scraped_urls[normalized_url] = response

            if self.enable_logging:
                debug.log(f"Scraping successful for {website_url}", category="tool")

            return response

        except RateLimitError:
            if self.enable_logging:
                debug.log(f"Rate limit exceeded for {website_url}", category="tool")
            raise  # Re-raise rate limit errors
        except Exception as e:
            if self.enable_logging:
                debug.log(f"Scraping failed for {website_url}: {str(e)}", category="tool")
            raise RuntimeError(f"Scraping failed: {str(e)}")
        finally:
            # Always close the client
            if self._client:
                self._client.close() 