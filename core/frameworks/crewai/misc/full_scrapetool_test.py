#!/usr/bin/env python3
"""
Full ScrapeTool Test
Tests ScrapeTool with all 57 URLs from recent Serper results to establish complete data extraction capabilities at scale.
"""

import json
import time
import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from typing import Dict, List, Any

class SimpleScrapeWebsiteTool:
    """Simplified version of ScrapeWebsiteTool without crewAI dependencies"""
    
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/96.0.4664.110 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://www.google.com/",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }
    
    def scrape(self, website_url: str) -> str:
        """Scrape website content"""
        try:
            page = requests.get(
                website_url,
                timeout=15,
                headers=self.headers,
                cookies={}
            )
            
            page.encoding = page.apparent_encoding
            parsed = BeautifulSoup(page.text, "html.parser")
            
            text = parsed.get_text(" ")
            text = re.sub("[ \t]+", " ", text)
            text = re.sub("\\s+\n\\s+", "\n", text)
            
            return text
            
        except Exception as e:
            raise Exception(f"Failed to scrape {website_url}: {str(e)}")

class FullScrapeToolTest:
    def __init__(self):
        self.scrape_tool = SimpleScrapeWebsiteTool()
        self.results = []
        self.start_time = None
        
    def load_urls_from_serper_results(self) -> List[Dict[str, str]]:
        """Load URLs from recent Serper test results"""
        
        # Load URLs from the recent Serper test results
        serper_files = [
            "serper_test_results_20250722_113857.json",
            "serper_test_results_20250722_113939.json", 
            "serper_test_results_20250722_114750.json",
            "serper_test_results_20250722_114907.json"
        ]
        
        all_urls = []
        
        for filename in serper_files:
            try:
                with open(filename, 'r') as f:
                    data = json.load(f)
                
                # Extract URLs from organic results
                for search_term, search_data in data.items():
                    if "raw_result" in search_data and "organic" in search_data["raw_result"]:
                        for result in search_data["raw_result"]["organic"]:
                            url = result.get("link", "")
                            title = result.get("title", "")
                            snippet = result.get("snippet", "")
                            
                            # Determine platform and type
                            platform, event_type = self._classify_url(url, title, snippet)
                            
                            all_urls.append({
                                "url": url,
                                "platform": platform,
                                "type": event_type,
                                "title": title,
                                "snippet": snippet,
                                "source_search": search_term
                            })
                            
            except Exception as e:
                print(f"Warning: Could not load {filename}: {e}")
        
        # Remove duplicates based on URL
        unique_urls = []
        seen_urls = set()
        
        for url_info in all_urls:
            if url_info["url"] not in seen_urls:
                unique_urls.append(url_info)
                seen_urls.add(url_info["url"])
        
        return unique_urls
    
    def _classify_url(self, url: str, title: str, snippet: str) -> tuple:
        """Classify URL by platform and type"""
        
        url_lower = url.lower()
        title_lower = title.lower()
        snippet_lower = snippet.lower()
        
        # Platform classification
        if "eventbrite" in url_lower:
            platform = "Eventbrite"
        elif "meetup" in url_lower:
            platform = "Meetup"
        elif "lu.ma" in url_lower or "luma" in url_lower:
            platform = "Lu.ma"
        elif "facebook" in url_lower:
            platform = "Facebook"
        elif "instagram" in url_lower:
            platform = "Instagram"
        elif "linkedin" in url_lower:
            platform = "LinkedIn"
        elif "twitter" in url_lower or "x.com" in url_lower:
            platform = "Twitter"
        elif "youtube" in url_lower:
            platform = "YouTube"
        elif "indeed" in url_lower:
            platform = "Job Site"
        elif "gdg.community" in url_lower:
            platform = "Google Developer Groups"
        elif "toronto.aitinkerers" in url_lower:
            platform = "Custom"
        else:
            platform = "Other"
        
        # Type classification
        if any(word in url_lower for word in ["/e/", "/event/", "tickets"]):
            event_type = "Specific Event"
        elif any(word in url_lower for word in ["/d/", "/find/", "/b/"]):
            event_type = "Directory Page"
        elif any(word in url_lower for word in ["/group/", "/groups/"]):
            event_type = "Group Page"
        elif any(word in url_lower for word in ["/jobs/", "indeed", "linkedin"]):
            event_type = "Job Listing"
        elif any(word in url_lower for word in ["/blog/", "/post/", "/article/"]):
            event_type = "Blog/Article"
        elif any(word in url_lower for word in ["/company/", "/business/"]):
            event_type = "Business Page"
        else:
            event_type = "Other"
        
        return platform, event_type
    
    def test_all_urls(self) -> List[Dict[str, Any]]:
        """Test all URLs with ScrapeTool and return results"""
        
        # Load URLs from Serper results
        all_urls = self.load_urls_from_serper_results()
        
        print(f"🔍 Loaded {len(all_urls)} unique URLs from Serper results")
        print()
        
        # Platform breakdown
        platform_counts = {}
        for url_info in all_urls:
            platform = url_info["platform"]
            platform_counts[platform] = platform_counts.get(platform, 0) + 1
        
        print("📊 URL Distribution by Platform:")
        for platform, count in sorted(platform_counts.items(), key=lambda x: x[1], reverse=True):
            print(f"   {platform}: {count} URLs")
        print()
        
        # Type breakdown
        type_counts = {}
        for url_info in all_urls:
            event_type = url_info["type"]
            type_counts[event_type] = type_counts.get(event_type, 0) + 1
        
        print("📋 URL Distribution by Type:")
        for event_type, count in sorted(type_counts.items(), key=lambda x: x[1], reverse=True):
            print(f"   {event_type}: {count} URLs")
        print()
        
        self.start_time = time.time()
        
        for i, url_info in enumerate(all_urls, 1):
            print(f"📄 [{i}/{len(all_urls)}] Testing: {url_info['platform']} - {url_info['type']}")
            print(f"   URL: {url_info['url']}")
            print(f"   Title: {url_info['title'][:80]}...")
            
            try:
                # Test the URL
                result = self._test_single_url(url_info)
                self.results.append(result)
                
                # Add delay to be respectful
                time.sleep(1)
                
            except Exception as e:
                print(f"   ❌ Error: {str(e)}")
                self.results.append({
                    "url": url_info["url"],
                    "platform": url_info["platform"],
                    "type": url_info["type"],
                    "title": url_info["title"],
                    "snippet": url_info["snippet"],
                    "source_search": url_info["source_search"],
                    "success": False,
                    "error": str(e),
                    "content_length": 0,
                    "extracted_data": {}
                })
            
            # Progress update every 10 URLs
            if i % 10 == 0:
                elapsed = time.time() - self.start_time
                avg_time = elapsed / i
                remaining = avg_time * (len(all_urls) - i)
                print(f"   ⏱️  Progress: {i}/{len(all_urls)} ({i/len(all_urls)*100:.1f}%) - Est. remaining: {remaining/60:.1f} min")
            
            print()
        
        return self.results
    
    def _test_single_url(self, url_info: Dict[str, str]) -> Dict[str, Any]:
        """Test a single URL and extract relevant event data"""
        
        url = url_info["url"]
        platform = url_info["platform"]
        event_type = url_info["type"]
        title = url_info["title"]
        snippet = url_info["snippet"]
        source_search = url_info["source_search"]
        
        # Scrape the URL
        content = self.scrape_tool.scrape(url)
        
        # Analyze the content
        extracted_data = self._extract_event_data(content, platform, event_type)
        
        return {
            "url": url,
            "platform": platform,
            "type": event_type,
            "title": title,
            "snippet": snippet,
            "source_search": source_search,
            "success": True,
            "content_length": len(content),
            "extracted_data": extracted_data,
            "raw_content_preview": content[:500] + "..." if len(content) > 500 else content
        }
    
    def _extract_event_data(self, content: str, platform: str, event_type: str) -> Dict[str, Any]:
        """Extract relevant event data from scraped content"""
        
        content_lower = content.lower()
        
        # Basic event data extraction
        extracted = {
            "has_date": False,
            "has_time": False,
            "has_location": False,
            "has_price": False,
            "has_description": False,
            "event_keywords": [],
            "platform_specific_data": {}
        }
        
        # Check for date patterns
        date_patterns = [
            r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2},?\s+\d{4}\b',
            r'\b\d{1,2}/\d{1,2}/\d{4}\b',
            r'\b\d{1,2}-\d{1,2}-\d{4}\b',
            r'\b\d{4}-\d{1,2}-\d{1,2}\b'
        ]
        
        for pattern in date_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                extracted["has_date"] = True
                break
        
        # Check for time patterns
        time_patterns = [
            r'\b\d{1,2}:\d{2}\s*(am|pm)\b',
            r'\b\d{1,2}:\d{2}\b'
        ]
        
        for pattern in time_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                extracted["has_time"] = True
                break
        
        # Check for location keywords
        location_keywords = ['venue', 'location', 'address', 'street', 'toronto', 'mississauga', 'oakville', 'ontario', 'canada']
        for keyword in location_keywords:
            if keyword in content_lower:
                extracted["has_location"] = True
                break
        
        # Check for price information
        price_patterns = [
            r'\$\d+',
            r'free',
            r'paid',
            r'ticket',
            r'registration'
        ]
        
        for pattern in price_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                extracted["has_price"] = True
                break
        
        # Check for event keywords
        event_keywords = ['networking', 'meetup', 'conference', 'workshop', 'event', 'seminar', 'panel', 'pitch', 'hackathon', 'summit']
        for keyword in event_keywords:
            if keyword in content_lower:
                extracted["event_keywords"].append(keyword)
        
        # Platform-specific extraction
        if platform == "Eventbrite":
            extracted["platform_specific_data"] = self._extract_eventbrite_data(content)
        elif platform == "Meetup":
            extracted["platform_specific_data"] = self._extract_meetup_data(content)
        elif platform == "Lu.ma":
            extracted["platform_specific_data"] = self._extract_luma_data(content)
        
        # Check if we have meaningful description
        if len(content) > 100 and any(keyword in content_lower for keyword in event_keywords):
            extracted["has_description"] = True
        
        return extracted
    
    def _extract_eventbrite_data(self, content: str) -> Dict[str, Any]:
        """Extract Eventbrite-specific data"""
        data = {}
        content_lower = content.lower()
        
        # Look for Eventbrite-specific patterns
        if 'eventbrite' in content_lower:
            data["platform_confirmed"] = True
        
        # Look for ticket information
        if 'ticket' in content_lower or 'register' in content_lower:
            data["has_tickets"] = True
        
        return data
    
    def _extract_meetup_data(self, content: str) -> Dict[str, Any]:
        """Extract Meetup-specific data"""
        data = {}
        content_lower = content.lower()
        
        # Look for Meetup-specific patterns
        if 'meetup' in content_lower:
            data["platform_confirmed"] = True
        
        # Look for RSVP information
        if 'rsvp' in content_lower or 'join' in content_lower:
            data["has_rsvp"] = True
        
        return data
    
    def _extract_luma_data(self, content: str) -> Dict[str, Any]:
        """Extract Lu.ma-specific data"""
        data = {}
        content_lower = content.lower()
        
        # Look for Lu.ma-specific patterns
        if 'lu.ma' in content_lower or 'luma' in content_lower:
            data["platform_confirmed"] = True
        
        return data
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate a comprehensive test report"""
        
        if not self.results:
            return {"error": "No results to analyze"}
        
        total_urls = len(self.results)
        successful_scrapes = len([r for r in self.results if r["success"]])
        failed_scrapes = total_urls - successful_scrapes
        
        # Platform breakdown
        platform_stats = {}
        for result in self.results:
            platform = result["platform"]
            if platform not in platform_stats:
                platform_stats[platform] = {"total": 0, "successful": 0, "failed": 0}
            
            platform_stats[platform]["total"] += 1
            if result["success"]:
                platform_stats[platform]["successful"] += 1
            else:
                platform_stats[platform]["failed"] += 1
        
        # Type breakdown
        type_stats = {}
        for result in self.results:
            event_type = result["type"]
            if event_type not in type_stats:
                type_stats[event_type] = {"total": 0, "successful": 0, "failed": 0}
            
            type_stats[event_type]["total"] += 1
            if result["success"]:
                type_stats[event_type]["successful"] += 1
            else:
                type_stats[event_type]["failed"] += 1
        
        # Data extraction analysis
        data_extraction_stats = {
            "has_date": 0,
            "has_time": 0,
            "has_location": 0,
            "has_price": 0,
            "has_description": 0
        }
        
        for result in self.results:
            if result["success"] and "extracted_data" in result:
                data = result["extracted_data"]
                for key in data_extraction_stats:
                    if data.get(key, False):
                        data_extraction_stats[key] += 1
        
        # Calculate percentages
        data_extraction_percentages = {}
        for key, count in data_extraction_stats.items():
            data_extraction_percentages[key] = (count / successful_scrapes * 100) if successful_scrapes > 0 else 0
        
        # Event keyword analysis
        event_keyword_counts = {}
        for result in self.results:
            if result["success"] and "extracted_data" in result:
                keywords = result["extracted_data"].get("event_keywords", [])
                for keyword in keywords:
                    event_keyword_counts[keyword] = event_keyword_counts.get(keyword, 0) + 1
        
        execution_time = time.time() - self.start_time if self.start_time else 0
        
        return {
            "test_summary": {
                "total_urls": total_urls,
                "successful_scrapes": successful_scrapes,
                "failed_scrapes": failed_scrapes,
                "success_rate": (successful_scrapes / total_urls * 100) if total_urls > 0 else 0,
                "execution_time_seconds": execution_time,
                "average_time_per_url": execution_time / total_urls if total_urls > 0 else 0
            },
            "platform_breakdown": platform_stats,
            "type_breakdown": type_stats,
            "data_extraction_analysis": {
                "raw_counts": data_extraction_stats,
                "percentages": data_extraction_percentages
            },
            "event_keyword_analysis": event_keyword_counts,
            "detailed_results": self.results
        }
    
    def save_results(self, filename: str = ""):
        """Save test results to JSON file"""
        
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"full_scrapetool_test_{timestamp}.json"
        
        report = self.generate_report()
        
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"💾 Results saved to: {filename}")
        return filename

def main():
    """Run the full ScrapeTool test"""
    
    print("🚀 Full ScrapeTool Test")
    print("=" * 50)
    print("Testing ScrapeTool with all URLs from recent Serper results")
    print("to establish complete data extraction capabilities at scale.")
    print()
    
    # Run the test
    tester = FullScrapeToolTest()
    results = tester.test_all_urls()
    
    # Generate and display report
    report = tester.generate_report()
    
    print("📊 Test Results Summary")
    print("=" * 50)
    
    summary = report["test_summary"]
    print(f"Total URLs Tested: {summary['total_urls']}")
    print(f"Successful Scrapes: {summary['successful_scrapes']}")
    print(f"Failed Scrapes: {summary['failed_scrapes']}")
    print(f"Success Rate: {summary['success_rate']:.1f}%")
    print(f"Execution Time: {summary['execution_time_seconds']:.1f} seconds ({summary['execution_time_seconds']/60:.1f} minutes)")
    print(f"Average Time per URL: {summary['average_time_per_url']:.1f} seconds")
    print()
    
    print("🏢 Platform Breakdown")
    print("-" * 30)
    for platform, stats in sorted(report["platform_breakdown"].items(), key=lambda x: x[1]["total"], reverse=True):
        success_rate = (stats["successful"] / stats["total"] * 100) if stats["total"] > 0 else 0
        print(f"{platform}: {stats['successful']}/{stats['total']} ({success_rate:.1f}%)")
    print()
    
    print("📋 Type Breakdown")
    print("-" * 30)
    for event_type, stats in sorted(report["type_breakdown"].items(), key=lambda x: x[1]["total"], reverse=True):
        success_rate = (stats["successful"] / stats["total"] * 100) if stats["total"] > 0 else 0
        print(f"{event_type}: {stats['successful']}/{stats['total']} ({success_rate:.1f}%)")
    print()
    
    print("📋 Data Extraction Analysis")
    print("-" * 30)
    percentages = report["data_extraction_analysis"]["percentages"]
    for data_type, percentage in percentages.items():
        print(f"{data_type.replace('_', ' ').title()}: {percentage:.1f}%")
    print()
    
    print("🏷️  Event Keyword Analysis")
    print("-" * 30)
    keyword_counts = report["event_keyword_analysis"]
    for keyword, count in sorted(keyword_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"{keyword}: {count} occurrences")
    print()
    
    # Save results
    filename = tester.save_results()
    
    print("✅ Test completed!")
    print(f"📄 Detailed results saved to: {filename}")
    
    return report

if __name__ == "__main__":
    main() 