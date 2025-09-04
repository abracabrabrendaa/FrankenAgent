#!/usr/bin/env python3
"""
ScrapeGraph OSS Local Test with Playwright
Tests ScrapeGraph OSS locally with Playwright JavaScript rendering using SmartScraperGraph.
Configured to use DeepSeek LLM (preferred), OpenAI, or local Ollama.
"""

import json
import time
import os
from typing import Dict, List, Any

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ Environment variables loaded from .env")
except ImportError:
    print("⚠️ python-dotenv not available, using system environment")

class ScrapeGraphOSSLocalTester:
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
    
    def test_platform_urls(self):
        """Test 10 platform-specific URLs with ScrapeGraph OSS"""
        
        # Same 10 URLs as before, but with specific prompts for date extraction
        test_urls = [
            {
                "url": "https://www.eventbrite.com/e/tech-networking-in-mississauga-tickets-1095170898639",
                "platform": "Eventbrite",
                "prompt": "Extract the event date, time, and location. Look for patterns like 'Thu, Jan 16, 2025 at 6:00 PM' or similar date formats. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.eventbrite.ca/e/ai-meetup-career-growth-for-it-enthusiasts-tickets-1422585795409",
                "platform": "Eventbrite", 
                "prompt": "Extract the event date, time, and location. Look for patterns like 'Sat, Jul 26, 2025 at 6:00 PM' or similar date formats. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.eventbrite.ca/e/toronto-blockchain-networking-mixer-vol-2-hackathon-101-tickets-1354016984249",
                "platform": "Eventbrite",
                "prompt": "Extract the event date, time, and location for this blockchain networking event. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://lu.ma/3kvla7ke",
                "platform": "Lu.ma",
                "prompt": "Extract the event date, time, and location from this Lu.ma event page. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://lu.ma/b9mtc0yv",
                "platform": "Lu.ma",
                "prompt": "Extract the event date, time, and location from this Lu.ma event page. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://toronto.aitinkerers.org/p/ai-tinkerers-toronto-april-2025-meetup-at-shopify",
                "platform": "Custom",
                "prompt": "Extract the event date, time, and location. This should be an April 2025 meetup at Shopify. Return as JSON with fields: date, time, location, description."
            },
            {
                "url": "https://www.meetup.com/toronto-ai/",
                "platform": "Meetup",
                "prompt": "Extract upcoming event dates, times, and locations from this Toronto AI meetup group page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.meetup.com/torontoprofessionals/",
                "platform": "Meetup",
                "prompt": "Extract upcoming event dates, times, and locations from this Toronto professionals meetup group page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.meetup.com/saas-software-as-a-business-founders/",
                "platform": "Meetup",
                "prompt": "Extract upcoming event dates, times, and locations from this SaaS founders meetup group page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            },
            {
                "url": "https://www.eventbrite.ca/d/canada--toronto/networking/",
                "platform": "Eventbrite Directory",
                "prompt": "Extract multiple upcoming event dates, times, and locations from this networking events directory page. Return as JSON with fields: events (array of event objects with date, time, location, title)."
            }
        ]
        
        results = []
        
        print("🔍 SCRAPEGRAPH OSS LOCAL TEST")
        print("=" * 60)
        print("Testing ScrapeGraph OSS locally with Playwright JavaScript rendering")
        print(f"LLM Config: {self.llm_config.get('llm', {}).get('model', 'No LLM')}")
        print(f"Browser: {self.llm_config.get('browser', {}).get('type', 'No browser')}")
        print()
        
        for i, url_info in enumerate(test_urls, 1):
            print(f"📄 [{i}/{len(test_urls)}] Testing: {url_info['platform']}")
            print(f"   URL: {url_info['url']}")
            print(f"   Prompt: {url_info['prompt'][:100]}...")
            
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
                    "prompt": url_info['prompt'],
                    "success": True,
                    "raw_result": result,
                    "extracted_content": extracted_content,
                    "content_length": len(extracted_content) if extracted_content else 0
                }
                
                # Display results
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
                    "url": url_info['url'],
                    "platform": url_info['platform'],
                    "prompt": url_info['prompt'],
                    "success": False,
                    "error": str(e),
                    "raw_result": None,
                    "extracted_content": None,
                    "content_length": 0
                })
            
            print()
            time.sleep(3)  # Be respectful
        
        return results
    
    def analyze_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze the ScrapeGraph OSS results for date extraction"""
        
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
                
            content = result.get("extracted_content", "")
            platform = result["platform"]
            
            # Track platform success
            if platform not in analysis["platform_success"]:
                analysis["platform_success"][platform] = {"total": 0, "successful": 0}
            analysis["platform_success"][platform]["total"] += 1
            analysis["platform_success"][platform]["successful"] += 1
            
            # Check if content is JSON
            try:
                json_data = json.loads(content)
                analysis["urls_with_json"] += 1
                
                # Analyze JSON structure
                has_dates = self._check_json_for_dates(json_data)
                has_times = self._check_json_for_times(json_data)
                has_locations = self._check_json_for_locations(json_data)
                
                if has_dates:
                    analysis["urls_with_dates"] += 1
                if has_times:
                    analysis["urls_with_times"] += 1
                if has_locations:
                    analysis["urls_with_locations"] += 1
                
                # Store structured data
                analysis["structured_data_found"].append({
                    "url": result["url"],
                    "platform": platform,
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
                has_locations = any(pattern in content_lower for pattern in ['location', 'venue', 'address', 'toronto', 'mississauga', 'shopify'])
                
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
                "date_extraction_rate": (analysis["urls_with_dates"] / successful_scrapes * 100) if successful_scrapes > 0 else 0
            },
            "platform_success": analysis["platform_success"],
            "structured_data_found": analysis["structured_data_found"],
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
    """Run the ScrapeGraph OSS local test"""
    
    tester = ScrapeGraphOSSLocalTester()
    
    # Check if ScrapeGraph OSS is available
    if not hasattr(tester, 'SmartScraperGraph'):
        print("❌ Cannot proceed without ScrapeGraph OSS library")
        print("Please install: pip install scrapegraphai")
        return
    
    results = tester.test_platform_urls()
    
    # Analyze results
    analysis = tester.analyze_results(results)
    
    print("📊 SCRAPEGRAPH OSS LOCAL TEST RESULTS")
    print("=" * 60)
    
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
    print("-" * 40)
    for platform, stats in analysis["platform_success"].items():
        success_rate = (stats["successful"] / stats["total"] * 100) if stats["total"] > 0 else 0
        print(f"{platform}: {stats['successful']}/{stats['total']} ({success_rate:.1f}%)")
    print()
    
    if analysis["structured_data_found"]:
        print("📅 STRUCTURED DATA FOUND")
        print("-" * 40)
        for data in analysis["structured_data_found"]:
            print(f"Platform: {data['platform']}")
            print(f"URL: {data['url']}")
            print(f"Has Dates: {data['has_dates']}, Times: {data['has_times']}, Locations: {data['has_locations']}")
            print(f"JSON Structure: {data['json_structure']}")
            print(f"Preview: {data['content_preview']}")
            print()
    
    # Save results
    with open("scrapegraph_oss_local_results.json", 'w') as f:
        json.dump(analysis, f, indent=2)
    
    print("💾 Results saved to: scrapegraph_oss_local_results.json")
    
    return analysis

if __name__ == "__main__":
    main() 