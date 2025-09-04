#!/usr/bin/env python3
"""
Improved Date Extraction Test
Tests enhanced regex patterns against 10 platform-specific URLs to extract modern event date formats.
"""

import json
import re
import time
import requests
from bs4 import BeautifulSoup
from datetime import datetime, date
from typing import Dict, List, Any

class ImprovedDateExtractor:
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/96.0.4664.110 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://www.google.com/",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }
        
        # Enhanced date patterns for modern event platforms
        self.date_patterns = [
            # Eventbrite style: "Thu, Jul 31 • 1:00 PM EDT"
            r'\b(mon|tue|wed|thu|fri|sat|sun),\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+\d{1,2}\s*[•·]\s*\d{1,2}:\d{2}\s*(am|pm)\s*(est|edt|cst|cdt|mst|mdt|pst|pdt)\b',
            
            # Standard format: "July 31, 2025 at 6:00 PM"
            r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2},?\s+\d{4}\s+(?:at\s+)?\d{1,2}:\d{2}\s*(am|pm)\b',
            
            # Short format: "Jul 31, 2025 at 6:00 PM"
            r'\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+\d{1,2},?\s+\d{4}\s+(?:at\s+)?\d{1,2}:\d{2}\s*(am|pm)\b',
            
            # Date only: "July 31, 2025"
            r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2},?\s+\d{4}\b',
            
            # Short date: "Jul 31, 2025"
            r'\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+\d{1,2},?\s+\d{4}\b',
            
            # ISO format: "2025-07-31"
            r'\b\d{4}-\d{1,2}-\d{1,2}\b',
            
            # US format: "07/31/2025"
            r'\b\d{1,2}/\d{1,2}/\d{4}\b',
            
            # Time only: "6:00 PM" or "18:00"
            r'\b\d{1,2}:\d{2}\s*(am|pm)\b',
            r'\b\d{1,2}:\d{2}\b',
            
            # Day of week: "Thursday, July 31"
            r'\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday),\s+(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2}\b',
            
            # Short day: "Thu, Jul 31"
            r'\b(mon|tue|wed|thu|fri|sat|sun),\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+\d{1,2}\b'
        ]
        
        self.month_map = {
            'january': 1, 'jan': 1, 'february': 2, 'feb': 2, 'march': 3, 'mar': 3,
            'april': 4, 'apr': 4, 'may': 5, 'june': 6, 'jun': 6, 'july': 7, 'jul': 7,
            'august': 8, 'aug': 8, 'september': 9, 'sep': 9, 'october': 10, 'oct': 10,
            'november': 11, 'nov': 11, 'december': 12, 'dec': 12
        }
        
        self.day_map = {
            'monday': 0, 'mon': 0, 'tuesday': 1, 'tue': 1, 'wednesday': 2, 'wed': 2,
            'thursday': 3, 'thu': 3, 'friday': 4, 'fri': 4, 'saturday': 5, 'sat': 5,
            'sunday': 6, 'sun': 6
        }
    
    def scrape_url(self, url: str) -> str:
        """Scrape website content"""
        try:
            page = requests.get(url, timeout=15, headers=self.headers, cookies={})
            page.encoding = page.apparent_encoding
            parsed = BeautifulSoup(page.text, "html.parser")
            text = parsed.get_text(" ")
            text = re.sub("[ \t]+", " ", text)
            text = re.sub("\\s+\n\\s+", "\n", text)
            return text
        except Exception as e:
            raise Exception(f"Failed to scrape {url}: {str(e)}")
    
    def extract_dates(self, content: str, title: str = "") -> Dict[str, Any]:
        """Extract dates using enhanced patterns"""
        
        full_text = (content + " " + title).lower()
        found_dates = []
        found_times = []
        
        for pattern in self.date_patterns:
            matches = re.findall(pattern, full_text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    # Handle multi-group matches
                    match_text = " ".join(match)
                else:
                    match_text = match
                
                # Try to parse the date
                parsed_date = self.parse_date(match_text)
                if parsed_date:
                    if "time" in pattern.lower() or ":" in match_text:
                        found_times.append({"text": match_text, "parsed": parsed_date})
                    else:
                        found_dates.append({"text": match_text, "parsed": parsed_date})
        
        return {
            "dates": found_dates,
            "times": found_times,
            "total_matches": len(found_dates) + len(found_times)
        }
    
    def parse_date(self, date_text: str) -> Dict[str, Any] | None:
        """Parse date text into structured format"""
        
        date_text = date_text.strip()
        
        # Handle Eventbrite style: "Thu, Jul 31 • 1:00 PM EDT"
        if "•" in date_text or "·" in date_text:
            parts = re.split(r'[•·]', date_text)
            if len(parts) >= 2:
                date_part = parts[0].strip()
                time_part = parts[1].strip()
                
                # Parse date part
                date_match = re.search(r'(mon|tue|wed|thu|fri|sat|sun),\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+(\d{1,2})', date_part)
                if date_match:
                    day_name, month_name, day = date_match.groups()
                    month = self.month_map.get(month_name.lower())
                    if month is None:
                        return None
                    day = int(day)
                    
                    # Estimate year (current year or next year)
                    current_year = date.today().year
                    estimated_date = date(current_year, month, day)
                    
                    # If the estimated date is in the past, try next year
                    if estimated_date < date.today():
                        estimated_date = date(current_year + 1, month, day)
                    
                    return {
                        "type": "eventbrite_style",
                        "day_name": day_name,
                        "month": month,
                        "day": day,
                        "year": estimated_date.year,
                        "time": time_part,
                        "full_text": date_text
                    }
        
        # Handle standard format: "July 31, 2025"
        date_match = re.search(r'(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+(\d{1,2}),?\s+(\d{4})', date_text)
        if date_match:
            month_name, day, year = date_match.groups()
            month = self.month_map.get(month_name.lower())
            return {
                "type": "standard_date",
                "month": month,
                "day": int(day),
                "year": int(year),
                "full_text": date_text
            }
        
        # Handle time only: "6:00 PM"
        time_match = re.search(r'(\d{1,2}):(\d{2})\s*(am|pm)?', date_text)
        if time_match:
            hour, minute, ampm = time_match.groups()
            return {
                "type": "time_only",
                "hour": int(hour),
                "minute": int(minute),
                "ampm": ampm,
                "full_text": date_text
            }
        
        return None
    
    def test_platform_urls(self):
        """Test 10 platform-specific URLs with improved date extraction"""
        
        # Selected 10 URLs focusing on platform-specific events
        test_urls = [
            {
                "url": "https://www.eventbrite.com/e/tech-networking-in-mississauga-tickets-1095170898639",
                "platform": "Eventbrite",
                "expected_format": "Thu, Jan 16, 2025 at 6:00 PM"
            },
            {
                "url": "https://www.eventbrite.ca/e/ai-meetup-career-growth-for-it-enthusiasts-tickets-1422585795409",
                "platform": "Eventbrite", 
                "expected_format": "Sat, Jul 26, 2025 at 6:00 PM"
            },
            {
                "url": "https://www.eventbrite.ca/e/toronto-blockchain-networking-mixer-vol-2-hackathon-101-tickets-1354016984249",
                "platform": "Eventbrite",
                "expected_format": "Blockchain event with date"
            },
            {
                "url": "https://lu.ma/3kvla7ke",
                "platform": "Lu.ma",
                "expected_format": "Lu.ma event format"
            },
            {
                "url": "https://lu.ma/b9mtc0yv",
                "platform": "Lu.ma",
                "expected_format": "Lu.ma event format"
            },
            {
                "url": "https://toronto.aitinkerers.org/p/ai-tinkerers-toronto-april-2025-meetup-at-shopify",
                "platform": "Custom",
                "expected_format": "April 2025 meetup"
            },
            {
                "url": "https://www.meetup.com/toronto-ai/",
                "platform": "Meetup",
                "expected_format": "Meetup group with events"
            },
            {
                "url": "https://www.meetup.com/torontoprofessionals/",
                "platform": "Meetup",
                "expected_format": "Professional meetup events"
            },
            {
                "url": "https://www.meetup.com/saas-software-as-a-business-founders/",
                "platform": "Meetup",
                "expected_format": "SaaS founders meetup"
            },
            {
                "url": "https://www.eventbrite.ca/d/canada--toronto/networking/",
                "platform": "Eventbrite Directory",
                "expected_format": "Directory with multiple events"
            }
        ]
        
        results = []
        
        print("🔍 IMPROVED DATE EXTRACTION TEST")
        print("=" * 50)
        print("Testing enhanced regex patterns on 10 platform-specific URLs")
        print()
        
        for i, url_info in enumerate(test_urls, 1):
            print(f"📄 [{i}/{len(test_urls)}] Testing: {url_info['platform']}")
            print(f"   URL: {url_info['url']}")
            print(f"   Expected: {url_info['expected_format']}")
            
            try:
                # Scrape the URL
                content = self.scrape_url(url_info['url'])
                
                # Extract dates with improved patterns
                date_results = self.extract_dates(content, url_info['expected_format'])
                
                result = {
                    "url": url_info['url'],
                    "platform": url_info['platform'],
                    "expected_format": url_info['expected_format'],
                    "success": True,
                    "content_length": len(content),
                    "date_results": date_results,
                    "content_preview": content[:300] + "..." if len(content) > 300 else content
                }
                
                # Display results
                if date_results["dates"]:
                    print(f"   ✅ DATES FOUND ({len(date_results['dates'])}):")
                    for date_info in date_results["dates"]:
                        print(f"      - {date_info['text']}")
                        if date_info['parsed']:
                            parsed = date_info['parsed']
                            if 'year' in parsed:
                                print(f"        Parsed: {parsed.get('month', '?')}/{parsed.get('day', '?')}/{parsed.get('year', '?')}")
                
                if date_results["times"]:
                    print(f"   ✅ TIMES FOUND ({len(date_results['times'])}):")
                    for time_info in date_results["times"]:
                        print(f"      - {time_info['text']}")
                
                if not date_results["dates"] and not date_results["times"]:
                    print(f"   ❌ No dates/times found")
                
                results.append(result)
                
            except Exception as e:
                print(f"   ❌ Error: {str(e)}")
                results.append({
                    "url": url_info['url'],
                    "platform": url_info['platform'],
                    "expected_format": url_info['expected_format'],
                    "success": False,
                    "error": str(e),
                    "content_length": 0,
                    "date_results": {"dates": [], "times": [], "total_matches": 0}
                })
            
            print()
            time.sleep(1)  # Be respectful
        
        return results
    
    def generate_report(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate analysis report"""
        
        total_urls = len(results)
        successful_scrapes = len([r for r in results if r["success"]])
        urls_with_dates = len([r for r in results if r["success"] and r["date_results"]["dates"]])
        urls_with_times = len([r for r in results if r["success"] and r["date_results"]["times"]])
        
        total_date_matches = sum(r["date_results"]["total_matches"] for r in results if r["success"])
        
        # Platform breakdown
        platform_stats = {}
        for result in results:
            platform = result["platform"]
            if platform not in platform_stats:
                platform_stats[platform] = {"total": 0, "with_dates": 0, "with_times": 0}
            
            platform_stats[platform]["total"] += 1
            if result["success"]:
                if result["date_results"]["dates"]:
                    platform_stats[platform]["with_dates"] += 1
                if result["date_results"]["times"]:
                    platform_stats[platform]["with_times"] += 1
        
        return {
            "summary": {
                "total_urls": total_urls,
                "successful_scrapes": successful_scrapes,
                "urls_with_dates": urls_with_dates,
                "urls_with_times": urls_with_times,
                "total_date_matches": total_date_matches,
                "success_rate": (successful_scrapes / total_urls * 100) if total_urls > 0 else 0,
                "date_extraction_rate": (urls_with_dates / successful_scrapes * 100) if successful_scrapes > 0 else 0
            },
            "platform_stats": platform_stats,
            "detailed_results": results
        }

def main():
    """Run the improved date extraction test"""
    
    extractor = ImprovedDateExtractor()
    results = extractor.test_platform_urls()
    
    # Generate report
    report = extractor.generate_report(results)
    
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 50)
    
    summary = report["summary"]
    print(f"Total URLs Tested: {summary['total_urls']}")
    print(f"Successful Scrapes: {summary['successful_scrapes']}")
    print(f"URLs with Dates: {summary['urls_with_dates']}")
    print(f"URLs with Times: {summary['urls_with_times']}")
    print(f"Total Date Matches: {summary['total_date_matches']}")
    print(f"Success Rate: {summary['success_rate']:.1f}%")
    print(f"Date Extraction Rate: {summary['date_extraction_rate']:.1f}%")
    print()
    
    print("🏢 PLATFORM BREAKDOWN")
    print("-" * 30)
    for platform, stats in report["platform_stats"].items():
        date_rate = (stats["with_dates"] / stats["total"] * 100) if stats["total"] > 0 else 0
        time_rate = (stats["with_times"] / stats["total"] * 100) if stats["total"] > 0 else 0
        print(f"{platform}: {stats['with_dates']}/{stats['total']} dates ({date_rate:.1f}%), {stats['with_times']}/{stats['total']} times ({time_rate:.1f}%)")
    print()
    
    # Save results
    with open("improved_date_extraction_results.json", 'w') as f:
        json.dump(report, f, indent=2)
    
    print("💾 Results saved to: improved_date_extraction_results.json")
    
    return report

if __name__ == "__main__":
    main() 