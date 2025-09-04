#!/usr/bin/env python3
"""
ScrapeGraph OSS - Scrape 71 Events Workflow (Local OSS Version)
Exact copy of the working OSS test, but targets the 71 events needing scraping.
"""

import json
import time
import os
import re
from typing import Dict, List, Any

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ Environment variables loaded from .env")
except ImportError:
    print("⚠️ python-dotenv not available, using system environment")

class Scrape71EventsWorkflow:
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
                        "timeout": 30000,  # 30 seconds timeout
                        "wait_for": "networkidle"  # Wait for network to be idle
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
                    "model": "gpt-4o-mini",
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
        
        print("❌ No LLM API key found (DEEPSEEK_API_KEY or OPENAI_API_KEY)")
        return {}
    
    def load_71_events(self):
        """Load the 71 events that need scraping from chunk files"""
        events_to_scrape = []
        
        # Load all chunk files and find events with poor data quality
        for i in range(1, 17):  # 16 chunks total
            chunk_file = f'crew_core/chunk_analysis_progress_{i}.json'
            if os.path.exists(chunk_file):
                try:
                    with open(chunk_file, 'r') as f:
                        chunk_data = json.load(f)
                        for event in chunk_data:
                            if event.get('data_quality') == 'poor':
                                original_event = event.get('original_event', {})
                                events_to_scrape.append({
                                    "url": original_event.get('url', ''),
                                    "title": original_event.get('title', ''),
                                    "search_term": original_event.get('search_term', ''),
                                    "domain": original_event.get('domain', ''),
                                    "score": event.get('score', 0)
                                })
                except Exception as e:
                    print(f"Error loading chunk {i}: {e}")
        
        print(f"📊 Found {len(events_to_scrape)} events needing scraping")
        return events_to_scrape
    
    def scrape_events(self, events: List[Dict]):
        """Scrape the 71 events using ScrapeGraph OSS - EXACT COPY OF WORKING TEST"""
        
        results = []
        
        print("🔍 SCRAPING 71 EVENTS WITH SCRAPEGRAPH OSS")
        print("=" * 60)
        print("Testing ScrapeGraph OSS locally with Playwright JavaScript rendering")
        print(f"LLM Config: {self.llm_config.get('llm', {}).get('model', 'No LLM')}")
        print(f"Browser: {self.llm_config.get('browser', {}).get('type', 'No browser')}")
        print()
        
        for i, event in enumerate(events, 1):
            url = event.get('url', '')
            title = event.get('title', '')
            domain = event.get('domain', '')
            
            if not url:
                print(f"⚠️  [{i}/{len(events)}] Skipping event with no URL")
                continue
            
            print(f"📄 [{i}/{len(events)}] Scraping: {domain}")
            print(f"   Title: {title[:60]}...")
            print(f"   URL: {url}")
            
            # EXACT SAME PROMPT STRUCTURE AS WORKING TEST
            prompt = f"Extract the event date, time, and location. Look for patterns like 'Thu, Jan 16, 2025 at 6:00 PM' or similar date formats. Return as JSON with fields: date, time, location, description. Event title: {title}"
            
            print(f"   Prompt: {prompt[:100]}...")
            
            try:
                # Create SmartScraperGraph instance - EXACT SAME AS WORKING TEST
                smart_scraper = self.SmartScraperGraph(
                    prompt=prompt,
                    source=url,
                    config=self.llm_config
                )
                
                # Run the scraping - EXACT SAME AS WORKING TEST
                print("   🔄 Running ScrapeGraph...")
                result = smart_scraper.run()
                
                # Extract the result - EXACT SAME AS WORKING TEST
                if isinstance(result, dict):
                    extracted_content = json.dumps(result, indent=2)
                else:
                    extracted_content = str(result)
                
                result_data = {
                    "url": url,
                    "platform": domain,
                    "prompt": prompt,
                    "success": True,
                    "raw_result": result,
                    "extracted_content": extracted_content,
                    "content_length": len(extracted_content) if extracted_content else 0
                }
                
                # Display results - EXACT SAME AS WORKING TEST
                print(f"   ✅ SUCCESS - Content length: {len(extracted_content)} chars")
                print(f"   📝 Extracted content preview:")
                preview = extracted_content[:300] + "..." if len(extracted_content) > 300 else extracted_content
                for line in preview.split('\n')[:5]:  # Show first 5 lines
                    if line.strip():
                        print(f"      {line.strip()}")
                
                results.append(result_data)
                
            except Exception as e:
                print(f"   ❌ Error: {str(e)}")
                results.append({
                    "url": url,
                    "platform": domain,
                    "prompt": prompt,
                    "success": False,
                    "error": str(e),
                    "raw_result": None,
                    "extracted_content": None,
                    "content_length": 0
                })
            
            print()
            time.sleep(3)  # Be respectful - EXACT SAME AS WORKING TEST
        
        return results
    
    def analyze_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze the ScrapeGraph OSS results - EXACT COPY OF WORKING TEST"""
        
        total_urls = len(results)
        successful_scrapes = len([r for r in results if r["success"]])
        
        # Analyze content for structured data
        analysis = {
            "urls_with_json": 0,
            "urls_with_dates": 0,
            "urls_with_times": 0,
            "urls_with_locations": 0,
            "structured_data_found": [],
            "platform_success": {}
        }
        
        for result in results:
            if not result["success"]:
                continue
                
            content = result.get("extracted_content", "").lower()
            platform = result["platform"]
            
            # Track platform success
            if platform not in analysis["platform_success"]:
                analysis["platform_success"][platform] = {"total": 0, "successful": 0}
            analysis["platform_success"][platform]["total"] += 1
            analysis["platform_success"][platform]["successful"] += 1
            
            # Check for JSON structure
            try:
                json_data = json.loads(result.get("extracted_content", "{}"))
                if isinstance(json_data, dict):
                    analysis["urls_with_json"] += 1
                    
                    # Check for specific fields
                    if self._check_json_for_dates(json_data):
                        analysis["urls_with_dates"] += 1
                    if self._check_json_for_times(json_data):
                        analysis["urls_with_times"] += 1
                    if self._check_json_for_locations(json_data):
                        analysis["urls_with_locations"] += 1
                    
                    analysis["structured_data_found"].append({
                        "url": result["url"],
                        "platform": platform,
                        "has_dates": self._check_json_for_dates(json_data),
                        "has_times": self._check_json_for_times(json_data),
                        "has_locations": self._check_json_for_locations(json_data),
                        "json_data": json_data
                    })
            except json.JSONDecodeError:
                # Not JSON, check for patterns in text
                date_patterns = [
                    r'\b(mon|tue|wed|thu|fri|sat|sun),\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+\d{1,2}',
                    r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2},?\s+\d{4}',
                    r'\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+\d{1,2},?\s+\d{4}',
                    r'\b\d{4}-\d{1,2}-\d{1,2}\b',
                    r'\b\d{1,2}/\d{1,2}/\d{4}\b'
                ]
                
                time_patterns = [
                    r'\b\d{1,2}:\d{2}\s*(am|pm)\b',
                    r'\b\d{1,2}:\d{2}\b'
                ]
                
                location_patterns = [
                    r'\b(toronto|mississauga|shopify|canada)\b',
                    r'\b(address|location|venue|place)\b'
                ]
                
                has_dates = any(re.search(pattern, content) for pattern in date_patterns)
                has_times = any(re.search(pattern, content) for pattern in time_patterns)
                has_locations = any(re.search(pattern, content) for pattern in location_patterns)
                
                if has_dates:
                    analysis["urls_with_dates"] += 1
                if has_times:
                    analysis["urls_with_times"] += 1
                if has_locations:
                    analysis["urls_with_locations"] += 1
        
        return {
            "summary": {
                "total_urls": total_urls,
                "successful_scrapes": successful_scrapes,
                "success_rate": (successful_scrapes / total_urls * 100) if total_urls > 0 else 0,
                "urls_with_json": analysis["urls_with_json"],
                "urls_with_dates": analysis["urls_with_dates"],
                "urls_with_times": analysis["urls_with_times"],
                "urls_with_locations": analysis["urls_with_locations"],
                "json_extraction_rate": (analysis["urls_with_json"] / successful_scrapes * 100) if successful_scrapes > 0 else 0
            },
            "platform_success": analysis["platform_success"],
            "structured_data_found": analysis["structured_data_found"],
            "detailed_results": results
        }
    
    def _check_json_for_dates(self, data: Any) -> bool:
        """Check if JSON data contains date information"""
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, str) and any(month in value.lower() for month in ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']):
                    return True
                if isinstance(value, dict) and self._check_json_for_dates(value):
                    return True
                if isinstance(value, list):
                    for item in value:
                        if self._check_json_for_dates(item):
                            return True
        return False
    
    def _check_json_for_times(self, data: Any) -> bool:
        """Check if JSON data contains time information"""
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, str) and re.search(r'\d{1,2}:\d{2}', value):
                    return True
                if isinstance(value, dict) and self._check_json_for_times(value):
                    return True
                if isinstance(value, list):
                    for item in value:
                        if self._check_json_for_times(item):
                            return True
        return False
    
    def _check_json_for_locations(self, data: Any) -> bool:
        """Check if JSON data contains location information"""
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, str) and any(location in value.lower() for location in ['toronto', 'mississauga', 'shopify', 'canada', 'venue', 'location']):
                    return True
                if isinstance(value, dict) and self._check_json_for_locations(value):
                    return True
                if isinstance(value, list):
                    for item in value:
                        if self._check_json_for_locations(item):
                            return True
        return False
    
    def save_results(self, results: List[Dict], filename: str = ""):
        """Save scraping results to file"""
        if not filename:
            timestamp = int(time.time())
            filename = f"scrape_71_events_results_{timestamp}.json"
        
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"💾 Results saved to: {filename}")
        return filename

def main():
    """Run the 71 events scraping workflow"""
    
    import re  # Import here for pattern matching
    
    workflow = Scrape71EventsWorkflow()
    
    # Check if workflow initialized properly
    if not workflow.llm_config:
        print("❌ Cannot proceed without LLM configuration")
        return
    
    # Load the 71 events that need scraping
    events = workflow.load_71_events()
    
    if not events:
        print("❌ No events found that need scraping")
        return
    
    print(f"🎯 Ready to scrape {len(events)} events")
    print("Press Enter to continue or Ctrl+C to cancel...")
    input()
    
    # Scrape the events
    results = workflow.scrape_events(events)
    
    # Analyze results - EXACT SAME AS WORKING TEST
    analysis = workflow.analyze_results(results)
    
    print("📊 SCRAPING COMPLETE")
    print("=" * 60)
    
    summary = analysis["summary"]
    print(f"Total URLs Tested: {summary['total_urls']}")
    print(f"Successful Scrapes: {summary['successful_scrapes']}")
    print(f"Success Rate: {summary['success_rate']:.1f}%")
    print(f"URLs with JSON: {summary['urls_with_json']}")
    print(f"URLs with Dates: {summary['urls_with_dates']}")
    print(f"URLs with Times: {summary['urls_with_times']}")
    print(f"URLs with Locations: {summary['urls_with_locations']}")
    print(f"JSON Extraction Rate: {summary['json_extraction_rate']:.1f}%")
    print()
    
    print("🏢 PLATFORM SUCCESS RATES")
    print("-" * 40)
    for platform, stats in analysis["platform_success"].items():
        success_rate = (stats["successful"] / stats["total"] * 100) if stats["total"] > 0 else 0
        print(f"{platform}: {stats['successful']}/{stats['total']} ({success_rate:.1f}%)")
    print()
    
    if analysis["structured_data_found"]:
        print("📅 STRUCTURED DATA FOUND")
        print("-" * 40)
        for data in analysis["structured_data_found"][:5]:  # Show first 5
            print(f"Platform: {data['platform']}")
            print(f"URL: {data['url']}")
            print(f"Has Dates: {data['has_dates']}, Times: {data['has_times']}, Locations: {data['has_locations']}")
            print()
    
    # Save results
    filename = workflow.save_results(results)
    
    print(f"💾 Complete results saved to: {filename}")
    
    return analysis

if __name__ == "__main__":
    main() 