#!/usr/bin/env python3

import os
import json
import requests
from typing import Any, Type, List
from crewai.tools import BaseTool, EnvVar
from pydantic import BaseModel, Field
from core.tools.logging.debug import debug

class URLValidationToolSchema(BaseModel):
    """Input for URLValidationTool."""
    url: str = Field(..., description="URL to validate as an event page")


class URLValidationTool(BaseTool):
    name: str = "Validate URL as Event Page"
    description: str = (
        "A tool that validates if a URL is an actual event page by inspecting its content. "
        "Checks for event characteristics like registration forms, event details, and event platforms."
    )
    args_schema: Type[BaseModel] = URLValidationToolSchema
    env_vars: List[EnvVar] = [
        EnvVar(name="SERPER_API_KEY", description="API key for Serper", required=True),
    ]

    def _is_event_page(self, url: str) -> dict:
        """Validate if URL is an event page using Serper API."""
        try:
            # Use Serper API to get page information
            headers = {
                "X-API-KEY": os.environ["SERPER_API_KEY"],
                "content-type": "application/json",
            }
            
            # Search for the specific URL to get page content
            payload = {
                "q": f"site:{url}",
                "num": 1
            }
            
            response = requests.post(
                "https://google.serper.dev/search",
                headers=headers,
                json=payload,
                timeout=10
            )
            response.raise_for_status()
            results = response.json()
            
            # Extract page content from results
            page_content = ""
            if "organic" in results and results["organic"]:
                page_content = results["organic"][0].get("snippet", "")
                page_title = results["organic"][0].get("title", "")
                page_content = f"{page_title} {page_content}"
            
            # Event page indicators
            event_keywords = [
                "event", "ticket", "register", "rsvp", "registration", "attend",
                "buy ticket", "get ticket", "book now", "sign up", "join us",
                "event details", "event information", "event date", "event time",
                "event location", "event venue", "event address"
            ]
            
            # Event platforms
            event_platforms = [
                "eventbrite", "meetup", "lu.ma", "eventbrite.com", "meetup.com",
                "luma.com", "ticketmaster", "brownpapertickets", "eventful"
            ]
            
            # Non-event indicators
            non_event_keywords = [
                "blog", "article", "news", "press release", "about us", "contact",
                "services", "products", "company", "business", "homepage"
            ]
            
            # Check for event characteristics
            event_score = 0
            non_event_score = 0
            
            # Check event keywords
            for keyword in event_keywords:
                if keyword.lower() in page_content.lower():
                    event_score += 1
            
            # Check event platforms
            for platform in event_platforms:
                if platform.lower() in url.lower() or platform.lower() in page_content.lower():
                    event_score += 2  # Higher weight for platforms
            
            # Check non-event indicators
            for keyword in non_event_keywords:
                if keyword.lower() in page_content.lower():
                    non_event_score += 1
            
            # Determine if it's an event page
            is_event = event_score > non_event_score and event_score >= 2
            
            return {
                "url": url,
                "is_event": is_event,
                "event_score": event_score,
                "non_event_score": non_event_score,
                "page_content_preview": page_content[:200] + "..." if len(page_content) > 200 else page_content,
                "validation_reason": f"Event indicators: {event_score}, Non-event indicators: {non_event_score}"
            }
            
        except Exception as e:
            # [migrated] removed get_display() - use logger.emit instead
            debug.log(f"Error validating URL {url}: {e}", category="validation")
            return {
                "url": url,
                "is_event": False,
                "error": str(e),
                "validation_reason": "Error during validation"
            }

    def _run(self, **kwargs: Any) -> Any:
        """Run the URL validation tool."""
        url = kwargs.get("url", "")
        if not url:
            return {"error": "No URL provided"}
        
        # [migrated] removed get_display() - use logger.emit instead
        debug.log(f"Validating URL: {url}", category="validation")
        
        result = self._is_event_page(url)
        
        if result.get("is_event"):
            debug.log(f"✅ Validated as event page: {url}", category="validation")
        else:
            debug.log(f"❌ Not an event page: {url}", category="validation")
        
        return json.dumps(result, indent=2) 