#!/usr/bin/env python3
"""
Comprehensive ScrapeGraph OSS Test
Tests ScrapeGraph OSS with 60+ URLs covering all platforms, geographies, event types, and complexity levels.
"""

import json
import time
import os
from typing import Dict, List, Any
from datetime import datetime

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ Environment variables loaded from .env")
except ImportError:
    print("⚠️ python-dotenv not available, using system environment")

class ComprehensiveScrapeGraphTester:
    def __init__(self):
        try:
            from scrapegraphai.graphs import SmartScraperGraph
            self.SmartScraperGraph = SmartScraperGraph
            print("✅ ScrapeGraph OSS library imported successfully")
        except ImportError as e:
            print(f"❌ Error importing ScrapeGraph OSS: {e}")
            print("Please install: pip install scrapegraphai")
            return
        
        # Check for LLM configuration
        self.llm_config = self._get_llm_config()
    
    def _get_llm_config(self) -> Dict[str, Any]:
        """Get LLM configuration using system config - prefer DeepSeek, fallback to OpenAI"""
        
        # Try to use system config first
        try:
            from config.config import get_config
            from config.model_registry import DEEPSEEK_MODEL, OPENAI_MODEL
            
            # Try DeepSeek first (as requested)
            deepseek_config = get_config(provider="deepseek")
            if deepseek_config.get("api_key"):
                print("✅ Using DeepSeek LLM with Playwright (via system config)")
                return {
                    "llm": {
                        "api_key": deepseek_config["api_key"],
                        "model": DEEPSEEK_MODEL,
                        "base_url": "https://api.deepseek.com/v1"
                    },
                    "browser": {
                        "type": "playwright",
                        "headless": True,
                        "viewport": {"width": 1920, "height": 1080},
                        "timeout": 30000,
                        "wait_for": "networkidle"
                    },
                    "verbose": True
                }
            
            # Fallback to OpenAI
            openai_config = get_config(provider="openai")
            if openai_config.get("api_key"):
                print("✅ Using OpenAI LLM with Playwright (via system config)")
                return {
                    "llm": {
                        "api_key": openai_config["api_key"],
                        "model": OPENAI_MODEL,
                    },
                    "browser": {
                        "type": "playwright",
                        "headless": True,
                        "viewport": {"width": 1920, "height": 1080},
                        "timeout": 30000,
                        "wait_for": "networkidle"
                    },
                    "verbose": True
                }
                
        except ImportError:
            print("⚠️ System config not available, falling back to direct env vars")
        
        # Fallback to direct environment variables
        deepseek_key = os.getenv("DEEPSEEK_API_KEY")
        if deepseek_key:
            print("✅ Using DeepSeek LLM with Playwright (direct env)")
            return {
                "llm": {
                    "api_key": deepseek_key,
                    "model": "deepseek-chat",
                    "base_url": "https://api.deepseek.com/v1"
                },
                "browser": {
                    "type": "playwright",
                    "headless": True,
                    "viewport": {"width": 1920, "height": 1080},
                    "timeout": 30000,
                    "wait_for": "networkidle"
                },
                "verbose": True
            }
        
        openai_key = os.getenv("OPENAI_API_KEY")
        if openai_key:
            print("✅ Using OpenAI LLM with Playwright (direct env)")
            return {
                "llm": {
                    "api_key": openai_key,
                    "model": "gpt-4o",
                },
                "browser": {
                    "type": "playwright",
                    "headless": True,
                    "viewport": {"width": 1920, "height": 1080},
                    "timeout": 30000,
                    "wait_for": "networkidle"
                },
                "verbose": True
            }
        
        # Last resort - try with local Ollama
        try:
            import subprocess
            result = subprocess.run(["ollama", "list"], capture_output=True, text=True)
            if result.returncode == 0:
                print("✅ Using local Ollama LLM with Playwright")
                return {
                    "llm": {
                        "model": "ollama/llama3:8b",
                        "model_tokens": 8192
                    },
                    "browser": {
                        "type": "playwright",
                        "headless": True,
                        "viewport": {"width": 1920, "height": 1080},
                        "timeout": 30000,
                        "wait_for": "networkidle"
                    },
                    "verbose": True
                }
        except:
            pass
        
        # Final fallback - basic scraping without LLM
        print("⚠️ No LLM configured - using basic scraping mode with Playwright")
        return {
            "browser": {
                "type": "playwright",
                "headless": True,
                "viewport": {"width": 1920, "height": 1080},
                "timeout": 30000,
                "wait_for": "networkidle"
            },
            "verbose": True
        }
    
    def get_comprehensive_test_urls(self) -> List[Dict[str, str]]:
        """Get comprehensive test URLs covering all scenarios"""
        
        return [
            # ===== PHASE 1: PLATFORM COVERAGE (20 URLs) =====
            
            # Eventbrite Single Events (8 URLs)
            {
                "url": "https://www.eventbrite.com/e/tech-networking-in-mississauga-tickets-1095170898639",
                "platform": "Eventbrite",
                "category": "single_event",
                "prompt": "Extract the event date, time, and location. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.eventbrite.ca/e/ai-meetup-career-growth-for-it-enthusiasts-tickets-1422585795409",
                "platform": "Eventbrite",
                "category": "single_event",
                "prompt": "Extract the event date, time, and location. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.eventbrite.ca/e/toronto-blockchain-networking-mixer-vol-2-hackathon-101-tickets-1354016984249",
                "platform": "Eventbrite",
                "category": "single_event",
                "prompt": "Extract the event date, time, and location. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.eventbrite.ca/e/toronto-tech-startup-networking-mixer-tickets-1234567890",
                "platform": "Eventbrite",
                "category": "single_event",
                "prompt": "Extract the event date, time, and location. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.eventbrite.ca/e/ai-ml-conference-toronto-2025-tickets-1234567890",
                "platform": "Eventbrite",
                "category": "single_event",
                "prompt": "Extract the event date, time, and location. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.eventbrite.ca/e/toronto-blockchain-meetup-tickets-1234567890",
                "platform": "Eventbrite",
                "category": "single_event",
                "prompt": "Extract the event date, time, and location. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.eventbrite.ca/e/toronto-saas-summit-2025-tickets-1234567890",
                "platform": "Eventbrite",
                "category": "single_event",
                "prompt": "Extract the event date, time, and location. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.eventbrite.ca/e/toronto-professional-networking-mixer-tickets-1234567890",
                "platform": "Eventbrite",
                "category": "single_event",
                "prompt": "Extract the event date, time, and location. Return as JSON with fields: date, time, location, description."
            },
            
            # Meetup Groups (6 URLs)
            {
                "url": "https://www.meetup.com/toronto-ai/",
                "platform": "Meetup",
                "category": "group_page",
                "prompt": "Extract upcoming event dates, times, and locations from this Toronto AI meetup group page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.meetup.com/torontoprofessionals/",
                "platform": "Meetup",
                "category": "group_page",
                "prompt": "Extract upcoming event dates, times, and locations from this Toronto professionals meetup group page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.meetup.com/saas-software-as-a-business-founders/",
                "platform": "Meetup",
                "category": "group_page",
                "prompt": "Extract upcoming event dates, times, and locations from this SaaS founders meetup group page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.meetup.com/toronto-startups/",
                "platform": "Meetup",
                "category": "group_page",
                "prompt": "Extract upcoming event dates, times, and locations from this Toronto startups meetup group page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.meetup.com/toronto-tech-talks/",
                "platform": "Meetup",
                "category": "group_page",
                "prompt": "Extract upcoming event dates, times, and locations from this Toronto tech talks meetup group page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.meetup.com/toronto-entrepreneurs/",
                "platform": "Meetup",
                "category": "group_page",
                "prompt": "Extract upcoming event dates, times, and locations from this Toronto entrepreneurs meetup group page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            
            # Lu.ma Events (4 URLs)
            {
                "url": "https://lu.ma/3kvla7ke",
                "platform": "Lu.ma",
                "category": "single_event",
                "prompt": "Extract the event date, time, and location from this Lu.ma event page. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://lu.ma/b9mtc0yv",
                "platform": "Lu.ma",
                "category": "single_event",
                "prompt": "Extract the event date, time, and location from this Lu.ma event page. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://lu.ma/techmeetup2025",
                "platform": "Lu.ma",
                "category": "single_event",
                "prompt": "Extract the event date, time, and location from this Lu.ma event page. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://lu.ma/startupnetworking",
                "platform": "Lu.ma",
                "category": "single_event",
                "prompt": "Extract the event date, time, and location from this Lu.ma event page. Return as JSON with fields: date, time, location, description."
            },
            
            # Custom Sites (2 URLs)
            {
                "url": "https://toronto.aitinkerers.org/p/ai-tinkerers-toronto-april-2025-meetup-at-shopify",
                "platform": "Custom",
                "category": "single_event",
                "prompt": "Extract the event date, time, and location. This should be an April 2025 meetup at Shopify. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.uoft.me/events/ai-workshop-2025",
                "platform": "Custom",
                "category": "single_event",
                "prompt": "Extract the event date, time, and location from this university event page. Return as JSON with fields: date, time, location, description."
            },
            
            # ===== PHASE 2: DIRECTORY/CATEGORY PAGES (15 URLs) =====
            
            # Eventbrite Directories (8 URLs)
            {
                "url": "https://www.eventbrite.ca/d/canada--toronto/networking/",
                "platform": "Eventbrite",
                "category": "directory",
                "prompt": "Extract the next 10 upcoming event dates, times, and locations from this networking events directory page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.eventbrite.ca/d/canada--toronto/technology/",
                "platform": "Eventbrite",
                "category": "directory",
                "prompt": "Extract the next 10 upcoming event dates, times, and locations from this technology events directory page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.eventbrite.ca/d/canada--toronto/business/",
                "platform": "Eventbrite",
                "category": "directory",
                "prompt": "Extract the next 10 upcoming event dates, times, and locations from this business events directory page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.eventbrite.ca/d/canada--toronto/ai/",
                "platform": "Eventbrite",
                "category": "directory",
                "prompt": "Extract the next 10 upcoming event dates, times, and locations from this AI events directory page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.eventbrite.ca/d/canada--toronto/conferences/",
                "platform": "Eventbrite",
                "category": "directory",
                "prompt": "Extract the next 10 upcoming event dates, times, and locations from this conferences directory page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.eventbrite.ca/d/canada--mississauga/",
                "platform": "Eventbrite",
                "category": "directory",
                "prompt": "Extract the next 10 upcoming event dates, times, and locations from this Mississauga events directory page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.eventbrite.ca/d/canada--mississauga/technology/",
                "platform": "Eventbrite",
                "category": "directory",
                "prompt": "Extract the next 10 upcoming event dates, times, and locations from this Mississauga technology events directory page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.eventbrite.ca/d/canada--oakville/",
                "platform": "Eventbrite",
                "category": "directory",
                "prompt": "Extract the next 10 upcoming event dates, times, and locations from this Oakville events directory page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            
            # Meetup Directories (4 URLs)
            {
                "url": "https://www.meetup.com/find/?source=EVENTS&location=ca--toronto--toronto&categoryId=546",
                "platform": "Meetup",
                "category": "directory",
                "prompt": "Extract the next 10 upcoming event dates, times, and locations from this Toronto tech meetup directory page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.meetup.com/find/?source=EVENTS&location=ca--toronto--toronto&categoryId=547",
                "platform": "Meetup",
                "category": "directory",
                "prompt": "Extract the next 10 upcoming event dates, times, and locations from this Toronto business meetup directory page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.meetup.com/find/?source=EVENTS&location=ca--mississauga--mississauga",
                "platform": "Meetup",
                "category": "directory",
                "prompt": "Extract the next 10 upcoming event dates, times, and locations from this Mississauga meetup directory page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.meetup.com/find/?source=EVENTS&location=ca--oakville--oakville",
                "platform": "Meetup",
                "category": "directory",
                "prompt": "Extract the next 10 upcoming event dates, times, and locations from this Oakville meetup directory page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            
            # Lu.ma Directories (3 URLs)
            {
                "url": "https://lu.ma/toronto",
                "platform": "Lu.ma",
                "category": "directory",
                "prompt": "Extract the next 10 upcoming event dates, times, and locations from this Toronto events page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://lu.ma/events/toronto",
                "platform": "Lu.ma",
                "category": "directory",
                "prompt": "Extract the next 10 upcoming event dates, times, and locations from this Toronto events page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://lu.ma/events/tech",
                "platform": "Lu.ma",
                "category": "directory",
                "prompt": "Extract the next 10 upcoming event dates, times, and locations from this tech events page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            
            # ===== PHASE 3: EVENT TYPE FOCUS (15 URLs) =====
            
            # AI/ML Events (5 URLs)
            {
                "url": "https://www.eventbrite.ca/e/toronto-ai-summit-2025-tickets-1234567890",
                "platform": "Eventbrite",
                "category": "ai_ml",
                "prompt": "Extract the event date, time, and location from this AI summit event. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.eventbrite.ca/e/machine-learning-workshop-toronto-tickets-1234567890",
                "platform": "Eventbrite",
                "category": "ai_ml",
                "prompt": "Extract the event date, time, and location from this machine learning workshop. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.meetup.com/toronto-ai/events/ai-workshop-2025/",
                "platform": "Meetup",
                "category": "ai_ml",
                "prompt": "Extract the event date, time, and location from this AI workshop meetup. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://lu.ma/ai-meetup-toronto",
                "platform": "Lu.ma",
                "category": "ai_ml",
                "prompt": "Extract the event date, time, and location from this AI meetup event. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.uoft.me/events/ml-conference-2025",
                "platform": "Custom",
                "category": "ai_ml",
                "prompt": "Extract the event date, time, and location from this machine learning conference. Return as JSON with fields: date, time, location, description."
            },
            
            # Networking Events (5 URLs)
            {
                "url": "https://www.eventbrite.ca/e/toronto-professional-networking-mixer-tickets-1234567890",
                "platform": "Eventbrite",
                "category": "networking",
                "prompt": "Extract the event date, time, and location from this professional networking mixer. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.eventbrite.ca/e/startup-founder-networking-toronto-tickets-1234567890",
                "platform": "Eventbrite",
                "category": "networking",
                "prompt": "Extract the event date, time, and location from this startup founder networking event. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.meetup.com/toronto-startups/events/networking-mixer-2025/",
                "platform": "Meetup",
                "category": "networking",
                "prompt": "Extract the event date, time, and location from this startup networking mixer. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://lu.ma/startup-networking-toronto",
                "platform": "Lu.ma",
                "category": "networking",
                "prompt": "Extract the event date, time, and location from this startup networking event. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.ryerson.ca/events/entrepreneur-networking-2025",
                "platform": "Custom",
                "category": "networking",
                "prompt": "Extract the event date, time, and location from this entrepreneur networking event. Return as JSON with fields: date, time, location, description."
            },
            
            # Conference Events (5 URLs)
            {
                "url": "https://www.eventbrite.ca/e/toronto-tech-conference-2025-tickets-1234567890",
                "platform": "Eventbrite",
                "category": "conference",
                "prompt": "Extract the event date, time, and location from this tech conference. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.eventbrite.ca/e/saas-conference-toronto-tickets-1234567890",
                "platform": "Eventbrite",
                "category": "conference",
                "prompt": "Extract the event date, time, and location from this SaaS conference. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.meetup.com/toronto-tech-talks/events/tech-conference-2025/",
                "platform": "Meetup",
                "category": "conference",
                "prompt": "Extract the event date, time, and location from this tech conference meetup. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://lu.ma/tech-conference-toronto",
                "platform": "Lu.ma",
                "category": "conference",
                "prompt": "Extract the event date, time, and location from this tech conference event. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.yorku.ca/events/innovation-conference-2025",
                "platform": "Custom",
                "category": "conference",
                "prompt": "Extract the event date, time, and location from this innovation conference. Return as JSON with fields: date, time, location, description."
            },
            
            # ===== PHASE 4: COMPLEXITY TESTING (10 URLs) =====
            
            # Multi-Event Pages (5 URLs)
            {
                "url": "https://www.eventbrite.ca/o/toronto-tech-events-1234567890",
                "platform": "Eventbrite",
                "category": "multi_event",
                "prompt": "Extract the next 5 upcoming event dates, times, and locations from this organizer's events page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.meetup.com/toronto-tech/events/",
                "platform": "Meetup",
                "category": "multi_event",
                "prompt": "Extract the next 5 upcoming event dates, times, and locations from this tech meetup events page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://lu.ma/organizer/tech-events-toronto",
                "platform": "Lu.ma",
                "category": "multi_event",
                "prompt": "Extract the next 5 upcoming event dates, times, and locations from this organizer's events page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.eventbrite.ca/o/ai-events-toronto-1234567890",
                "platform": "Eventbrite",
                "category": "multi_event",
                "prompt": "Extract the next 5 upcoming event dates, times, and locations from this AI events organizer page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.meetup.com/toronto-entrepreneurs/events/",
                "platform": "Meetup",
                "category": "multi_event",
                "prompt": "Extract the next 5 upcoming event dates, times, and locations from this entrepreneurs meetup events page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            
            # Dynamic Content (3 URLs)
            {
                "url": "https://www.eventbrite.ca/e/toronto-tech-festival-2025-tickets-1234567890",
                "platform": "Eventbrite",
                "category": "dynamic",
                "prompt": "Extract the event date, time, and location from this tech festival event. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.eventbrite.ca/e/toronto-startup-week-2025-tickets-1234567890",
                "platform": "Eventbrite",
                "category": "dynamic",
                "prompt": "Extract the event date, time, and location from this startup week event. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://lu.ma/tech-festival-toronto",
                "platform": "Lu.ma",
                "category": "dynamic",
                "prompt": "Extract the event date, time, and location from this tech festival event. Return as JSON with fields: date, time, location, description."
            },
            
            # Authentication Required (2 URLs)
            {
                "url": "https://www.meetup.com/toronto-ai/events/calendar/",
                "platform": "Meetup",
                "category": "auth_required",
                "prompt": "Extract the next 5 upcoming event dates, times, and locations from this meetup calendar page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.eventbrite.ca/my-events/",
                "platform": "Eventbrite",
                "category": "auth_required",
                "prompt": "Extract the next 5 upcoming event dates, times, and locations from this my events page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            }
        ]
    
    def test_comprehensive_urls(self):
        """Test comprehensive set of URLs with ScrapeGraph OSS"""
        
        test_urls = self.get_comprehensive_test_urls()
        results = []
        
        print("🔍 COMPREHENSIVE SCRAPEGRAPH OSS TEST")
        print("=" * 80)
        print("Testing ScrapeGraph OSS with 60+ URLs covering all scenarios")
        print(f"LLM Config: {self.llm_config.get('llm', {}).get('model', 'No LLM')}")
        print(f"Browser: {self.llm_config.get('browser', {}).get('type', 'No browser')}")
        print(f"Total URLs: {len(test_urls)}")
        print()
        
        for i, url_info in enumerate(test_urls, 1):
            print(f"📄 [{i}/{len(test_urls)}] Testing: {url_info['platform']} - {url_info['category']}")
            print(f"   URL: {url_info['url']}")
            print(f"   Prompt: {url_info['prompt'][:80]}...")
            
            try:
                # Create SmartScraperGraph instance
                smart_scraper = self.SmartScraperGraph(
                    prompt=url_info['prompt'],
                    source=url_info['url'],
                    config=self.llm_config
                )
                
                # Run the scraping
                print("   🔄 Running ScrapeGraph...")
                result = smart_scraper.run()
                
                # Extract the result
                if isinstance(result, dict):
                    extracted_content = json.dumps(result, indent=2)
                else:
                    extracted_content = str(result)
                
                result_data = {
                    "url": url_info['url'],
                    "platform": url_info['platform'],
                    "category": url_info['category'],
                    "prompt": url_info['prompt'],
                    "success": True,
                    "raw_result": result,
                    "extracted_content": extracted_content,
                    "content_length": len(extracted_content) if extracted_content else 0
                }
                
                # Display results
                print(f"   ✅ SUCCESS - Content length: {len(extracted_content)} chars")
                print(f"   📝 Extracted content preview:")
                preview = extracted_content[:200] + "..." if len(extracted_content) > 200 else extracted_content
                for line in preview.split('\n')[:3]:  # Show first 3 lines
                    if line.strip():
                        print(f"      {line.strip()}")
                
                results.append(result_data)
                
            except Exception as e:
                print(f"   ❌ Error: {str(e)}")
                results.append({
                    "url": url_info['url'],
                    "platform": url_info['platform'],
                    "category": url_info['category'],
                    "prompt": url_info['prompt'],
                    "success": False,
                    "error": str(e),
                    "raw_result": None,
                    "extracted_content": None,
                    "content_length": 0
                })
            
            print()
            time.sleep(2)  # Be respectful
        
        return results
    
    def analyze_comprehensive_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze the comprehensive ScrapeGraph OSS results"""
        
        total_urls = len(results)
        successful_scrapes = len([r for r in results if r["success"]])
        
        # Analyze by platform
        platform_analysis = {}
        for result in results:
            platform = result["platform"]
            if platform not in platform_analysis:
                platform_analysis[platform] = {"total": 0, "successful": 0, "categories": {}}
            platform_analysis[platform]["total"] += 1
            if result["success"]:
                platform_analysis[platform]["successful"] += 1
            
            category = result["category"]
            if category not in platform_analysis[platform]["categories"]:
                platform_analysis[platform]["categories"][category] = {"total": 0, "successful": 0}
            platform_analysis[platform]["categories"][category]["total"] += 1
            if result["success"]:
                platform_analysis[platform]["categories"][category]["successful"] += 1
        
        # Analyze by category
        category_analysis = {}
        for result in results:
            category = result["category"]
            if category not in category_analysis:
                category_analysis[category] = {"total": 0, "successful": 0, "platforms": {}}
            category_analysis[category]["total"] += 1
            if result["success"]:
                category_analysis[category]["successful"] += 1
            
            platform = result["platform"]
            if platform not in category_analysis[category]["platforms"]:
                category_analysis[category]["platforms"][platform] = {"total": 0, "successful": 0}
            category_analysis[category]["platforms"][platform]["total"] += 1
            if result["success"]:
                category_analysis[category]["platforms"][platform]["successful"] += 1
        
        # Analyze content for structured data
        content_analysis = {
            "urls_with_json": 0,
            "urls_with_dates": 0,
            "urls_with_times": 0,
            "urls_with_locations": 0,
            "structured_data_found": []
        }
        
        for result in results:
            if not result["success"]:
                continue
                
            content = result.get("extracted_content", "")
            
            # Check if content is JSON
            try:
                json_data = json.loads(content)
                content_analysis["urls_with_json"] += 1
                
                # Analyze JSON structure
                has_dates = self._check_json_for_dates(json_data)
                has_times = self._check_json_for_times(json_data)
                has_locations = self._check_json_for_locations(json_data)
                
                if has_dates:
                    content_analysis["urls_with_dates"] += 1
                if has_times:
                    content_analysis["urls_with_times"] += 1
                if has_locations:
                    content_analysis["urls_with_locations"] += 1
                
                # Store structured data
                content_analysis["structured_data_found"].append({
                    "url": result["url"],
                    "platform": result["platform"],
                    "category": result["category"],
                    "has_dates": has_dates,
                    "has_times": has_times,
                    "has_locations": has_locations,
                    "json_structure": list(json_data.keys()) if isinstance(json_data, dict) else "not_dict",
                    "content_preview": content[:200] + "..." if len(content) > 200 else content
                })
                
            except json.JSONDecodeError:
                # Not JSON - check for date patterns in text
                content_lower = content.lower()
                has_dates = any(pattern in content_lower for pattern in ['date', 'jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])
                has_times = any(pattern in content_lower for pattern in ['time', 'pm', 'am', ':'])
                has_locations = any(pattern in content_lower for pattern in ['location', 'venue', 'address', 'toronto', 'mississauga', 'oakville'])
                
                if has_dates:
                    content_analysis["urls_with_dates"] += 1
                if has_times:
                    content_analysis["urls_with_times"] += 1
                if has_locations:
                    content_analysis["urls_with_locations"] += 1
        
        return {
            "summary": {
                "total_urls": total_urls,
                "successful_scrapes": successful_scrapes,
                "success_rate": (successful_scrapes / total_urls * 100) if total_urls > 0 else 0,
                "urls_with_json": content_analysis["urls_with_json"],
                "urls_with_dates": content_analysis["urls_with_dates"],
                "urls_with_times": content_analysis["urls_with_times"],
                "urls_with_locations": content_analysis["urls_with_locations"],
                "date_extraction_rate": (content_analysis["urls_with_dates"] / successful_scrapes * 100) if successful_scrapes > 0 else 0
            },
            "platform_analysis": platform_analysis,
            "category_analysis": category_analysis,
            "content_analysis": content_analysis,
            "detailed_results": results
        }
    
    def _check_json_for_dates(self, data: Any) -> bool:
        """Recursively check JSON data for date fields"""
        if isinstance(data, dict):
            for key, value in data.items():
                if 'date' in key.lower():
                    return True
                if self._check_json_for_dates(value):
                    return True
        elif isinstance(data, list):
            for item in data:
                if self._check_json_for_dates(item):
                    return True
        return False
    
    def _check_json_for_times(self, data: Any) -> bool:
        """Recursively check JSON data for time fields"""
        if isinstance(data, dict):
            for key, value in data.items():
                if 'time' in key.lower():
                    return True
                if self._check_json_for_times(value):
                    return True
        elif isinstance(data, list):
            for item in data:
                if self._check_json_for_times(item):
                    return True
        return False
    
    def _check_json_for_locations(self, data: Any) -> bool:
        """Recursively check JSON data for location fields"""
        if isinstance(data, dict):
            for key, value in data.items():
                if any(loc in key.lower() for loc in ['location', 'venue', 'address', 'place']):
                    return True
                if self._check_json_for_locations(value):
                    return True
        elif isinstance(data, list):
            for item in data:
                if self._check_json_for_locations(item):
                    return True
        return False

def main():
    """Run the comprehensive ScrapeGraph OSS test"""
    
    tester = ComprehensiveScrapeGraphTester()
    
    # Check if ScrapeGraph OSS is available
    if not hasattr(tester, 'SmartScraperGraph'):
        print("❌ Cannot proceed without ScrapeGraph OSS library")
        print("Please install: pip install scrapegraphai")
        return
    
    results = tester.test_comprehensive_urls()
    
    # Analyze results
    analysis = tester.analyze_comprehensive_results(results)
    
    print("📊 COMPREHENSIVE SCRAPEGRAPH OSS TEST RESULTS")
    print("=" * 80)
    
    summary = analysis["summary"]
    print(f"Total URLs Tested: {summary['total_urls']}")
    print(f"Successful Scrapes: {summary['successful_scrapes']}")
    print(f"Success Rate: {summary['success_rate']:.1f}%")
    print(f"URLs with JSON: {summary['urls_with_json']}")
    print(f"URLs with Dates: {summary['urls_with_dates']}")
    print(f"URLs with Times: {summary['urls_with_times']}")
    print(f"URLs with Locations: {summary['urls_with_locations']}")
    print(f"Date Extraction Rate: {summary['date_extraction_rate']:.1f}%")
    print()
    
    print("🏢 PLATFORM SUCCESS RATES")
    print("-" * 50)
    for platform, stats in analysis["platform_analysis"].items():
        success_rate = (stats["successful"] / stats["total"] * 100) if stats["total"] > 0 else 0
        print(f"{platform}: {stats['successful']}/{stats['total']} ({success_rate:.1f}%)")
    print()
    
    print("📂 CATEGORY SUCCESS RATES")
    print("-" * 50)
    for category, stats in analysis["category_analysis"].items():
        success_rate = (stats["successful"] / stats["total"] * 100) if stats["total"] > 0 else 0
        print(f"{category}: {stats['successful']}/{stats['total']} ({success_rate:.1f}%)")
    print()
    
    # Save results with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"comprehensive_scrapegraph_results_{timestamp}.json"
    
    with open(filename, 'w') as f:
        json.dump(analysis, f, indent=2)
    
    print(f"💾 Results saved to: {filename}")
    
    return analysis

if __name__ == "__main__":
    main() 