#!/usr/bin/env python3
"""
ScrapeGraph OSS Date Extraction Test
Tests the existing ScrapeGraph OSS tool against 10 platform-specific URLs to extract event dates.
"""

import json
import time
import os
import re
from typing import Dict, List, Any
from scrapegraph_tool import ScrapegraphScrapeTool

class ScrapeGraphOSSTester:
    def __init__(self):
        # Check for API key
        self.api_key = os.getenv("SCRAPEGRAPH_API_KEY")
        if not self.api_key:
            print("❌ SCRAPEGRAPH_API_KEY environment variable not set")
            print("Please set your ScrapeGraph API key:")
            print("export SCRAPEGRAPH_API_KEY='your_api_key_here'")
            return
        
        print(f"✅ Using ScrapeGraph API key: {self.api_key[:8]}...")
    
    def test_platform_urls(self):
        """Test 10 platform-specific URLs with ScrapeGraph OSS"""
        
        # Same 10 URLs as before, but with specific prompts for date extraction
        test_urls = [
            {
                "url": "https://www.eventbrite.com/e/tech-networking-in-mississauga-tickets-1095170898639",
                "platform": "Eventbrite",
                "prompt": "Extract the event date, time, and location. Look for patterns like 'Thu, Jan 16, 2025 at 6:00 PM' or similar date formats."
            },
            {
                "url": "https://www.eventbrite.ca/e/ai-meetup-career-growth-for-it-enthusiasts-tickets-1422585795409",
                "platform": "Eventbrite", 
                "prompt": "Extract the event date, time, and location. Look for patterns like 'Sat, Jul 26, 2025 at 6:00 PM' or similar date formats."
            },
            {
                "url": "https://www.eventbrite.ca/e/toronto-blockchain-networking-mixer-vol-2-hackathon-101-tickets-1354016984249",
                "platform": "Eventbrite",
                "prompt": "Extract the event date, time, and location for this blockchain networking event."
            },
            {
                "url": "https://lu.ma/3kvla7ke",
                "platform": "Lu.ma",
                "prompt": "Extract the event date, time, and location from this Lu.ma event page."
            },
            {
                "url": "https://lu.ma/b9mtc0yv",
                "platform": "Lu.ma",
                "prompt": "Extract the event date, time, and location from this Lu.ma event page."
            },
            {
                "url": "https://toronto.aitinkerers.org/p/ai-tinkerers-toronto-april-2025-meetup-at-shopify",
                "platform": "Custom",
                "prompt": "Extract the event date, time, and location. This should be an April 2025 meetup at Shopify."
            },
            {
                "url": "https://www.meetup.com/toronto-ai/",
                "platform": "Meetup",
                "prompt": "Extract upcoming event dates, times, and locations from this Toronto AI meetup group page."
            },
            {
                "url": "https://www.meetup.com/torontoprofessionals/",
                "platform": "Meetup",
                "prompt": "Extract upcoming event dates, times, and locations from this Toronto professionals meetup group page."
            },
            {
                "url": "https://www.meetup.com/saas-software-as-a-business-founders/",
                "platform": "Meetup",
                "prompt": "Extract upcoming event dates, times, and locations from this SaaS founders meetup group page."
            },
            {
                "url": "https://www.eventbrite.ca/d/canada--toronto/networking/",
                "platform": "Eventbrite Directory",
                "prompt": "Extract multiple upcoming event dates, times, and locations from this networking events directory page."
            }
        ]
        
        results = []
        
        print("🔍 SCRAPEGRAPH OSS DATE EXTRACTION TEST")
        print("=" * 60)
        print("Testing ScrapeGraph OSS with JavaScript rendering on 10 platform URLs")
        print()
        
        for i, url_info in enumerate(test_urls, 1):
            print(f"📄 [{i}/{len(test_urls)}] Testing: {url_info['platform']}")
            print(f"   URL: {url_info['url']}")
            print(f"   Prompt: {url_info['prompt']}")
            
            try:
                # Create ScrapeGraph tool instance
                scraper = ScrapegraphScrapeTool(
                    website_url=url_info['url'],
                    user_prompt=url_info['prompt'],
                    api_key=self.api_key,
                    enable_logging=True
                )
                
                # Run the scraping
                response = scraper._run()
                
                # Extract the result
                if isinstance(response, dict) and "result" in response:
                    extracted_content = response["result"]
                else:
                    extracted_content = str(response)
                
                result = {
                    "url": url_info['url'],
                    "platform": url_info['platform'],
                    "prompt": url_info['prompt'],
                    "success": True,
                    "raw_response": response,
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
                
                results.append(result)
                
            except Exception as e:
                print(f"   ❌ Error: {str(e)}")
                results.append({
                    "url": url_info['url'],
                    "platform": url_info['platform'],
                    "prompt": url_info['prompt'],
                    "success": False,
                    "error": str(e),
                    "raw_response": None,
                    "extracted_content": None,
                    "content_length": 0
                })
            
            print()
            time.sleep(2)  # Be respectful to API
        
        return results
    
    def analyze_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze the ScrapeGraph results for date extraction"""
        
        total_urls = len(results)
        successful_scrapes = len([r for r in results if r["success"]])
        
        # Analyze content for date patterns
        date_analysis = {
            "urls_with_dates": 0,
            "urls_with_times": 0,
            "urls_with_locations": 0,
            "date_patterns_found": [],
            "platform_success": {}
        }
        
        for result in results:
            if not result["success"]:
                continue
                
            content = result.get("extracted_content", "").lower()
            platform = result["platform"]
            
            # Track platform success
            if platform not in date_analysis["platform_success"]:
                date_analysis["platform_success"][platform] = {"total": 0, "successful": 0}
            date_analysis["platform_success"][platform]["total"] += 1
            date_analysis["platform_success"][platform]["successful"] += 1
            
            # Look for date patterns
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
            
            # Check for patterns
            has_dates = any(re.search(pattern, content) for pattern in date_patterns)
            has_times = any(re.search(pattern, content) for pattern in time_patterns)
            has_locations = any(re.search(pattern, content) for pattern in location_patterns)
            
            if has_dates:
                date_analysis["urls_with_dates"] += 1
            if has_times:
                date_analysis["urls_with_times"] += 1
            if has_locations:
                date_analysis["urls_with_locations"] += 1
            
            # Store found patterns
            if has_dates or has_times:
                date_analysis["date_patterns_found"].append({
                    "url": result["url"],
                    "platform": platform,
                    "has_dates": has_dates,
                    "has_times": has_times,
                    "has_locations": has_locations,
                    "content_preview": content[:100] + "..." if len(content) > 100 else content
                })
        
        return {
            "summary": {
                "total_urls": total_urls,
                "successful_scrapes": successful_scrapes,
                "success_rate": (successful_scrapes / total_urls * 100) if total_urls > 0 else 0,
                "urls_with_dates": date_analysis["urls_with_dates"],
                "urls_with_times": date_analysis["urls_with_times"],
                "urls_with_locations": date_analysis["urls_with_locations"],
                "date_extraction_rate": (date_analysis["urls_with_dates"] / successful_scrapes * 100) if successful_scrapes > 0 else 0
            },
            "platform_success": date_analysis["platform_success"],
            "date_patterns_found": date_analysis["date_patterns_found"],
            "detailed_results": results
        }

def main():
    """Run the ScrapeGraph OSS test"""
    
    import re  # Import here for pattern matching
    
    tester = ScrapeGraphOSSTester()
    
    # Check if API key is available
    if not tester.api_key:
        print("❌ Cannot proceed without ScrapeGraph API key")
        return
    
    results = tester.test_platform_urls()
    
    # Analyze results
    analysis = tester.analyze_results(results)
    
    print("📊 SCRAPEGRAPH OSS TEST RESULTS")
    print("=" * 60)
    
    summary = analysis["summary"]
    print(f"Total URLs Tested: {summary['total_urls']}")
    print(f"Successful Scrapes: {summary['successful_scrapes']}")
    print(f"Success Rate: {summary['success_rate']:.1f}%")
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
    
    if analysis["date_patterns_found"]:
        print("📅 DATE PATTERNS FOUND")
        print("-" * 40)
        for pattern in analysis["date_patterns_found"]:
            print(f"Platform: {pattern['platform']}")
            print(f"URL: {pattern['url']}")
            print(f"Has Dates: {pattern['has_dates']}, Times: {pattern['has_times']}, Locations: {pattern['has_locations']}")
            print(f"Preview: {pattern['content_preview']}")
            print()
    
    # Save results
    with open("scrapegraph_oss_results.json", 'w') as f:
        json.dump(analysis, f, indent=2)
    
    print("💾 Results saved to: scrapegraph_oss_results.json")
    
    return analysis

if __name__ == "__main__":
    main() 