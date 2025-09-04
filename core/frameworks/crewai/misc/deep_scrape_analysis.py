#!/usr/bin/env python3
"""
Deep Scrape Analysis
Analyzes the actual scraped content to provide specific insights about:
1. Event relevance and future vs past events
2. Platform multi-results analysis
3. Detailed event type analysis (workshops, pitch, panels, etc.)
"""

import json
import re
from datetime import datetime, date
from typing import Dict, List, Any
from collections import defaultdict

class DeepScrapeAnalyzer:
    def __init__(self, results_file: str):
        self.results_file = results_file
        self.results = None
        self.load_results()
        
    def load_results(self):
        """Load the scrape results"""
        with open(self.results_file, 'r') as f:
            data = json.load(f)
        self.results = data["detailed_results"]
        
    def analyze_future_vs_past_events(self):
        """Analyze events by future vs past dates"""
        
        future_events = []
        past_events = []
        no_date_events = []
        current_date = date.today()
        
        # Date patterns to look for
        date_patterns = [
            r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2},?\s+\d{4}\b',
            r'\b\d{1,2}/\d{1,2}/\d{4}\b',
            r'\b\d{1,2}-\d{1,2}-\d{4}\b',
            r'\b\d{4}-\d{1,2}-\d{1,2}\b'
        ]
        
        month_map = {
            'january': 1, 'february': 2, 'march': 3, 'april': 4,
            'may': 5, 'june': 6, 'july': 7, 'august': 8,
            'september': 9, 'october': 10, 'november': 11, 'december': 12
        }
        
        for result in self.results:
            if not result["success"]:
                continue
                
            content = result.get("raw_content_preview", "") or ""
            title = result.get("title", "") or ""
            url = result.get("url", "") or ""
            platform = result.get("platform", "") or ""
            
            # Look for dates in content and title
            found_date = None
            
            for pattern in date_patterns:
                matches = re.findall(pattern, content + " " + title, re.IGNORECASE)
                if matches and len(matches) > 0:
                    match = matches[0]
                    try:
                        if isinstance(match, tuple):
                            # Handle month name format
                            month_name, day, year = match
                            month = month_map[month_name.lower()]
                            day = int(day.replace(',', ''))
                            year = int(year)
                        else:
                            # Handle numeric format
                            if '/' in match:
                                parts = match.split('/')
                                if len(parts) == 3:
                                    month, day, year = int(parts[0]), int(parts[1]), int(parts[2])
                                else:
                                    continue
                            elif '-' in match:
                                parts = match.split('-')
                                if len(parts) == 3:
                                    if len(parts[0]) == 4:  # YYYY-MM-DD
                                        year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
                                    else:  # MM-DD-YYYY
                                        month, day, year = int(parts[0]), int(parts[1]), int(parts[2])
                                else:
                                    continue
                            else:
                                continue
                        
                        found_date = date(year, month, day)
                        break
                    except (ValueError, KeyError):
                        continue
            
            event_info = {
                "url": url,
                "title": title,
                "platform": platform,
                "content_preview": content[:200] + "..." if len(content) > 200 else content,
                "extracted_data": result.get("extracted_data", {}),
                "source_search": result.get("source_search", "")
            }
            
            if found_date:
                if found_date >= current_date:
                    future_events.append({**event_info, "date": found_date})
                else:
                    past_events.append({**event_info, "date": found_date})
            else:
                no_date_events.append(event_info)
        
        return {
            "future_events": future_events,
            "past_events": past_events,
            "no_date_events": no_date_events,
            "summary": {
                "total_events": len(future_events) + len(past_events) + len(no_date_events),
                "future_count": len(future_events),
                "past_count": len(past_events),
                "no_date_count": len(no_date_events)
            }
        }
    
    def analyze_platform_multi_results(self):
        """Analyze platform directory pages for multiple events"""
        
        directory_pages = []
        multi_event_platforms = []
        
        for result in self.results:
            if not result["success"]:
                continue
                
            if result["type"] == "Directory Page":
                content = result.get("raw_content_preview", "") or ""
                title = result.get("title", "") or ""
                url = result.get("url", "") or ""
                platform = result.get("platform", "") or ""
                
                # Look for multiple events in directory pages
                event_indicators = [
                    r'\d+\s+events?',
                    r'multiple\s+events?',
                    r'upcoming\s+events?',
                    r'future\s+events?',
                    r'next\s+events?',
                    r'event\s+list',
                    r'calendar',
                    r'schedule'
                ]
                
                multi_event_found = False
                for pattern in event_indicators:
                    if re.search(pattern, content, re.IGNORECASE):
                        multi_event_found = True
                        break
                
                directory_info = {
                    "url": url,
                    "title": title,
                    "platform": platform,
                    "content_preview": content[:300] + "..." if len(content) > 300 else content,
                    "has_multiple_events": multi_event_found,
                    "source_search": result.get("source_search", "")
                }
                
                directory_pages.append(directory_info)
                
                if multi_event_found:
                    multi_event_platforms.append(directory_info)
        
        return {
            "directory_pages": directory_pages,
            "multi_event_platforms": multi_event_platforms,
            "summary": {
                "total_directory_pages": len(directory_pages),
                "multi_event_pages": len(multi_event_platforms)
            }
        }
    
    def analyze_event_types_detailed(self):
        """Detailed analysis of specific event types"""
        
        event_types = {
            "workshop": [],
            "pitch": [],
            "panel": [],
            "conference": [],
            "networking": [],
            "meetup": [],
            "hackathon": [],
            "seminar": [],
            "summit": []
        }
        
        for result in self.results:
            if not result["success"]:
                continue
                
            content = result.get("raw_content_preview", "")
            title = result.get("title", "")
            url = result.get("url", "")
            platform = result.get("platform", "")
            extracted_data = result.get("extracted_data", {})
            
            # Check for specific event types
            content_lower = (content + " " + title).lower()
            
            event_info = {
                "url": url,
                "title": title,
                "platform": platform,
                "content_preview": content[:250] + "..." if len(content) > 250 else content,
                "extracted_data": extracted_data,
                "source_search": result.get("source_search", "")
            }
            
            # Workshop events
            if any(word in content_lower for word in ["workshop", "hands-on", "training", "skill-building"]):
                event_types["workshop"].append(event_info)
            
            # Pitch events
            if any(word in content_lower for word in ["pitch", "pitch competition", "startup pitch", "investor pitch"]):
                event_types["pitch"].append(event_info)
            
            # Panel events
            if any(word in content_lower for word in ["panel", "panel discussion", "expert panel", "speaker panel"]):
                event_types["panel"].append(event_info)
            
            # Conference events
            if any(word in content_lower for word in ["conference", "convention", "symposium", "summit"]):
                event_types["conference"].append(event_info)
            
            # Networking events
            if any(word in content_lower for word in ["networking", "mixer", "social", "connect"]):
                event_types["networking"].append(event_info)
            
            # Meetup events
            if any(word in content_lower for word in ["meetup", "meet up", "group meeting"]):
                event_types["meetup"].append(event_info)
            
            # Hackathon events
            if any(word in content_lower for word in ["hackathon", "hack", "coding competition"]):
                event_types["hackathon"].append(event_info)
            
            # Seminar events
            if any(word in content_lower for word in ["seminar", "lecture", "presentation"]):
                event_types["seminar"].append(event_info)
            
            # Summit events
            if any(word in content_lower for word in ["summit", "leadership summit", "executive summit"]):
                event_types["summit"].append(event_info)
        
        return event_types
    
    def analyze_specific_events_only(self):
        """Analyze only the 30 specific events"""
        
        specific_events = []
        
        for result in self.results:
            if not result["success"] and result["type"] == "Specific Event":
                continue
                
            if result["type"] == "Specific Event":
                content = result.get("raw_content_preview", "")
                title = result.get("title", "")
                url = result.get("url", "")
                platform = result.get("platform", "")
                extracted_data = result.get("extracted_data", {})
                
                # Extract key information
                event_info = {
                    "url": url,
                    "title": title,
                    "platform": platform,
                    "content_preview": content[:300] + "..." if len(content) > 300 else content,
                    "extracted_data": extracted_data,
                    "source_search": result.get("source_search", ""),
                    "content_length": result.get("content_length", 0)
                }
                
                specific_events.append(event_info)
        
        return specific_events
    
    def generate_detailed_report(self):
        """Generate comprehensive detailed report"""
        
        print("🔍 DEEP SCRAPE ANALYSIS")
        print("=" * 60)
        print()
        
        # 1. Future vs Past Events Analysis
        print("📅 FUTURE VS PAST EVENTS ANALYSIS")
        print("-" * 40)
        
        date_analysis = self.analyze_future_vs_past_events()
        summary = date_analysis["summary"]
        
        print(f"Total Events Analyzed: {summary['total_events']}")
        print(f"Future Events: {summary['future_count']}")
        print(f"Past Events: {summary['past_count']}")
        print(f"No Date Events: {summary['no_date_count']}")
        print()
        
        if date_analysis["future_events"]:
            print("🎯 FUTURE EVENTS (Most Relevant):")
            for i, event in enumerate(date_analysis["future_events"][:10], 1):
                print(f"{i}. {event['title']}")
                print(f"   Platform: {event['platform']}")
                print(f"   Date: {event['date']}")
                print(f"   URL: {event['url']}")
                print()
        
        # 2. Platform Multi-Results Analysis
        print("🏢 PLATFORM MULTI-RESULTS ANALYSIS")
        print("-" * 40)
        
        platform_analysis = self.analyze_platform_multi_results()
        platform_summary = platform_analysis["summary"]
        
        print(f"Directory Pages Found: {platform_summary['total_directory_pages']}")
        print(f"Multi-Event Pages: {platform_summary['multi_event_pages']}")
        print()
        
        if platform_analysis["multi_event_platforms"]:
            print("📋 MULTI-EVENT PLATFORM PAGES:")
            for i, page in enumerate(platform_analysis["multi_event_platforms"][:5], 1):
                print(f"{i}. {page['title']}")
                print(f"   Platform: {page['platform']}")
                print(f"   URL: {page['url']}")
                print()
        
        # 3. Detailed Event Type Analysis
        print("🎪 DETAILED EVENT TYPE ANALYSIS")
        print("-" * 40)
        
        event_types = self.analyze_event_types_detailed()
        
        for event_type, events in event_types.items():
            if events:
                print(f"{event_type.upper()} EVENTS ({len(events)} found):")
                for i, event in enumerate(events[:3], 1):  # Show top 3 of each type
                    print(f"  {i}. {event['title']}")
                    print(f"     Platform: {event['platform']}")
                    print(f"     URL: {event['url']}")
                    if event['extracted_data'].get('has_date'):
                        print(f"     Has Date: ✅")
                    if event['extracted_data'].get('has_location'):
                        print(f"     Has Location: ✅")
                    print()
        
        # 4. Specific Events Deep Dive
        print("🎯 SPECIFIC EVENTS DEEP DIVE")
        print("-" * 40)
        
        specific_events = self.analyze_specific_events_only()
        print(f"Specific Events Found: {len(specific_events)}")
        print()
        
        # Group by platform
        platform_groups = defaultdict(list)
        for event in specific_events:
            platform_groups[event["platform"]].append(event)
        
        for platform, events in platform_groups.items():
            print(f"{platform.upper()} SPECIFIC EVENTS ({len(events)}):")
            for i, event in enumerate(events[:3], 1):  # Show top 3 per platform
                print(f"  {i}. {event['title']}")
                print(f"     URL: {event['url']}")
                print(f"     Content Length: {event['content_length']} chars")
                print(f"     Keywords: {', '.join(event['extracted_data'].get('event_keywords', []))}")
                print()
        
        return {
            "date_analysis": date_analysis,
            "platform_analysis": platform_analysis,
            "event_types": event_types,
            "specific_events": specific_events
        }

def main():
    """Run the deep analysis"""
    
    # Use the most recent results file
    results_file = "full_scrapetool_test_20250722_121801.json"
    
    analyzer = DeepScrapeAnalyzer(results_file)
    report = analyzer.generate_detailed_report()
    
    # Save detailed report
    with open("deep_scrape_analysis_report.json", 'w') as f:
        json.dump(report, f, indent=2)
    
    print("💾 Detailed analysis saved to: deep_scrape_analysis_report.json")
    
    return report

if __name__ == "__main__":
    main() 