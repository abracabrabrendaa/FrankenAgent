#!/usr/bin/env python3
"""
Simple Serper to ScrapeGraph Test
Takes Serper results, filters for relevant events, and extracts detailed data.
"""

import json
import time
import os
from typing import Dict, List, Any
from datetime import datetime
from urllib.parse import urlparse

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ Environment variables loaded")
except ImportError:
    print("⚠️ python-dotenv not available")

class SerperToScrapeGraphTest:
    def __init__(self):
        # Load ScrapeGraph
        try:
            from scrapegraphai.graphs import SmartScraperGraph
            self.SmartScraperGraph = SmartScraperGraph
            print("✅ ScrapeGraph OSS loaded")
        except ImportError as e:
            print(f"❌ Error loading ScrapeGraph: {e}")
            return
        
        # Get LLM config
        self.llm_config = self._get_llm_config()
        
        # Relevance keywords for filtering
        self.relevant_keywords = [
            'ai', 'artificial intelligence', 'machine learning', 'ml', 'deep learning',
            'startup', 'founder', 'entrepreneur', 'pitch', 'accelerator', 'investor',
            'blockchain', 'saas', 'b2b', 'enterprise', 'scale', 'growth',
            'tech', 'technology', 'innovation', 'networking'
        ]
        
        # Exclude keywords (too broad)
        self.exclude_keywords = [
            'job', 'career', 'employment', 'hire', 'recruit',
            'course', 'training', 'education', 'school', 'university',
            'general', 'social', 'party', 'meet', 'casual'
        ]
    
    def _get_llm_config(self) -> Dict[str, Any]:
        """Get LLM configuration - prefer DeepSeek"""
        deepseek_key = os.getenv("DEEPSEEK_API_KEY")
        if deepseek_key:
            print("✅ Using DeepSeek LLM")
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
        
        # Fallback to OpenAI
        openai_key = os.getenv("OPENAI_API_KEY")
        if openai_key:
            print("✅ Using OpenAI LLM")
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
        
        print("❌ No LLM API key found")
        return {}
    
    def load_serper_results(self, filename: str = "crew_core/serper_test_results_20250722_114907.json") -> Dict[str, Any]:
        """Load Serper results from JSON file"""
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
            print(f"✅ Loaded Serper results from {filename}")
            return data
        except Exception as e:
            print(f"❌ Error loading Serper results: {e}")
            return {}
    
    def filter_relevant_urls(self, serper_data: Dict[str, Any]) -> List[Dict[str, str]]:
        """Filter Serper results for relevant event URLs"""
        relevant_urls = []
        
        print("\n🔍 FILTERING FOR RELEVANT EVENTS")
        print("=" * 50)
        
        for search_term, result_data in serper_data.items():
            if 'raw_result' not in result_data or 'organic' not in result_data['raw_result']:
                continue
                
            organic_results = result_data['raw_result']['organic']
            
            for result in organic_results:
                url = result.get('link', '')
                title = result.get('title', '').lower()
                snippet = result.get('snippet', '').lower()
                
                # Skip non-event platforms
                if not any(platform in url for platform in ['eventbrite', 'meetup', 'lu.ma']):
                    continue
                
                # Check for relevant keywords
                has_relevant = any(keyword in title or keyword in snippet for keyword in self.relevant_keywords)
                has_excluded = any(keyword in title or keyword in snippet for keyword in self.exclude_keywords)
                
                # Skip if too broad or irrelevant
                if has_excluded or not has_relevant:
                    continue
                
                # Determine URL type and prompt
                url_type = self._classify_url(url)
                if not url_type:
                    continue
                
                relevant_urls.append({
                    "url": url,
                    "title": result.get('title', ''),
                    "snippet": result.get('snippet', ''),
                    "search_term": search_term,
                    "url_type": url_type,
                    "prompt": self._get_prompt_for_url_type(url_type)
                })
                
                print(f"✅ {url_type}: {result.get('title', '')[:60]}...")
        
        print(f"\n📊 Found {len(relevant_urls)} relevant URLs")
        return relevant_urls
    
    def _classify_url(self, url: str) -> str:
        """Classify URL type for appropriate scraping"""
        if '/e/' in url and 'eventbrite' in url:
            return "eventbrite_single_event"
        elif '/d/' in url and 'eventbrite' in url:
            return "eventbrite_directory"
        elif '/o/' in url and 'eventbrite' in url:
            return "eventbrite_organizer"
        elif '/events/' in url and 'meetup' in url:
            return "meetup_single_event"
        elif '/find/' in url and 'meetup' in url:
            return "meetup_directory"
        elif 'meetup.com' in url and not '/find/' in url and not '/events/' in url:
            return "meetup_group"
        elif 'lu.ma' in url:
            return "luma_event"
        else:
            return "unknown"
    
    def _get_prompt_for_url_type(self, url_type: str) -> str:
        """Get appropriate prompt for URL type"""
        prompts = {
            "eventbrite_single_event": "Extract the event date, time, location, and description. Return as JSON with fields: date, time, location, description, title.",
            "eventbrite_directory": "Extract the next 5 upcoming event dates, times, and locations from this directory page. Return as JSON with fields: events (array of event objects with date, time, location, title).",
            "eventbrite_organizer": "Extract the next 5 upcoming event dates, times, and locations from this organizer page. Return as JSON with fields: events (array of event objects with date, time, location, title).",
            "meetup_single_event": "Extract the event date, time, location, and description. Return as JSON with fields: date, time, location, description, title.",
            "meetup_directory": "Extract the next 5 upcoming event dates, times, and locations from this directory page. Return as JSON with fields: events (array of event objects with date, time, location, title).",
            "meetup_group": "Extract the next 5 upcoming event dates, times, and locations from this meetup group page. Return as JSON with fields: events (array of event objects with date, time, location, title).",
            "luma_event": "Extract the event date, time, location, and description. Return as JSON with fields: date, time, location, description, title."
        }
        return prompts.get(url_type, "Extract event information. Return as JSON.")
    
    def run_scrapegraph_extraction(self, urls: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """Run ScrapeGraph extraction on filtered URLs"""
        if not self.llm_config:
            print("❌ No LLM configuration available")
            return []
        
        print(f"\n🚀 RUNNING SCRAPEGRAPH EXTRACTION")
        print("=" * 50)
        
        results = []
        
        for i, url_data in enumerate(urls, 1):
            url = url_data["url"]
            prompt = url_data["prompt"]
            
            print(f"\n{i}/{len(urls)}: {url_data['title'][:50]}...")
            
            try:
                # Create SmartScraperGraph instance
                scraper = self.SmartScraperGraph(
                    prompt=prompt,
                    source=url,
                    config=self.llm_config
                )
                
                # Run ScrapeGraph
                result = scraper.run()
                
                # Parse result
                try:
                    if isinstance(result, str):
                        extracted_data = json.loads(result)
                    else:
                        extracted_data = result
                except json.JSONDecodeError:
                    extracted_data = {"error": "JSON parsing failed", "raw": str(result)}
                
                # Store result
                results.append({
                    "url": url,
                    "title": url_data["title"],
                    "search_term": url_data["search_term"],
                    "url_type": url_data["url_type"],
                    "prompt": prompt,
                    "success": "error" not in extracted_data,
                    "extracted_data": extracted_data,
                    "timestamp": datetime.now().isoformat()
                })
                
                print(f"   ✅ Success: {extracted_data.get('date', 'No date')} - {extracted_data.get('time', 'No time')}")
                
                # Rate limiting
                time.sleep(2)
                
            except Exception as e:
                print(f"   ❌ Error: {e}")
                results.append({
                    "url": url,
                    "title": url_data["title"],
                    "search_term": url_data["search_term"],
                    "url_type": url_data["url_type"],
                    "prompt": prompt,
                    "success": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                })
        
        return results
    
    def analyze_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze extraction results"""
        print(f"\n📊 ANALYZING RESULTS")
        print("=" * 50)
        
        total = len(results)
        successful = sum(1 for r in results if r.get('success', False))
        success_rate = (successful / total * 100) if total > 0 else 0
        
        # Count events with dates
        events_with_dates = 0
        events_with_times = 0
        events_with_locations = 0
        
        for result in results:
            if result.get('success', False):
                data = result.get('extracted_data', {})
                
                # Check for dates
                if self._has_date(data):
                    events_with_dates += 1
                
                # Check for times
                if self._has_time(data):
                    events_with_times += 1
                
                # Check for locations
                if self._has_location(data):
                    events_with_locations += 1
        
        analysis = {
            "total_urls": total,
            "successful_extractions": successful,
            "success_rate": success_rate,
            "events_with_dates": events_with_dates,
            "events_with_times": events_with_times,
            "events_with_locations": events_with_locations,
            "date_extraction_rate": (events_with_dates / successful * 100) if successful > 0 else 0,
            "time_extraction_rate": (events_with_times / successful * 100) if successful > 0 else 0,
            "location_extraction_rate": (events_with_locations / successful * 100) if successful > 0 else 0
        }
        
        print(f"📈 Success Rate: {success_rate:.1f}% ({successful}/{total})")
        print(f"📅 Events with Dates: {events_with_dates} ({analysis['date_extraction_rate']:.1f}%)")
        print(f"⏰ Events with Times: {events_with_times} ({analysis['time_extraction_rate']:.1f}%)")
        print(f"📍 Events with Locations: {events_with_locations} ({analysis['location_extraction_rate']:.1f}%)")
        
        return analysis
    
    def _has_date(self, data: Any) -> bool:
        """Check if data contains a date"""
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, str) and any(month in value.lower() for month in ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december']):
                    return True
                elif isinstance(value, dict):
                    if self._has_date(value):
                        return True
                elif isinstance(value, list):
                    for item in value:
                        if self._has_date(item):
                            return True
        return False
    
    def _has_time(self, data: Any) -> bool:
        """Check if data contains a time"""
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, str) and any(time_indicator in value.lower() for time_indicator in ['am', 'pm', ':', 'o\'clock', 'morning', 'afternoon', 'evening']):
                    return True
                elif isinstance(value, dict):
                    if self._has_time(value):
                        return True
                elif isinstance(value, list):
                    for item in value:
                        if self._has_time(item):
                            return True
        return False
    
    def _has_location(self, data: Any) -> bool:
        """Check if data contains a location"""
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, str) and any(location_indicator in value.lower() for location_indicator in ['toronto', 'mississauga', 'oakville', 'street', 'avenue', 'road', 'building', 'centre', 'center', 'hall', 'room']):
                    return True
                elif isinstance(value, dict):
                    if self._has_location(value):
                        return True
                elif isinstance(value, list):
                    for item in value:
                        if self._has_location(item):
                            return True
        return False
    
    def save_results(self, results: List[Dict[str, Any]], analysis: Dict[str, Any]):
        """Save results to JSON file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"crew_core/serper_scrapegraph_test_results_{timestamp}.json"
        
        output = {
            "summary": analysis,
            "results": results,
            "timestamp": timestamp,
            "test_type": "serper_to_scrapegraph_relevant_events"
        }
        
        with open(filename, 'w') as f:
            json.dump(output, f, indent=2)
        
        print(f"\n💾 Results saved to {filename}")
        return filename

def main():
    """Run the complete test"""
    print("🎯 SERPER TO SCRAPEGRAPH RELEVANT EVENTS TEST")
    print("=" * 60)
    
    # Initialize tester
    tester = SerperToScrapeGraphTest()
    if not tester.llm_config:
        print("❌ Cannot proceed without LLM configuration")
        return
    
    # Load Serper results
    serper_data = tester.load_serper_results()
    if not serper_data:
        print("❌ Cannot proceed without Serper data")
        return
    
    # Filter for relevant URLs
    relevant_urls = tester.filter_relevant_urls(serper_data)
    if not relevant_urls:
        print("❌ No relevant URLs found")
        return
    
    # Limit to top 10 most relevant for testing
    test_urls = relevant_urls[:10]
    print(f"\n🧪 Testing top {len(test_urls)} most relevant URLs")
    
    # Run ScrapeGraph extraction
    results = tester.run_scrapegraph_extraction(test_urls)
    
    # Analyze results
    analysis = tester.analyze_results(results)
    
    # Save results
    filename = tester.save_results(results, analysis)
    
    print(f"\n✅ Test completed! Check {filename} for detailed results")

if __name__ == "__main__":
    main() 