#!/usr/bin/env python3
"""
Display ScrapeGraph Results
Simple script to display comprehensive ScrapeGraph results in a readable format.
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Any

def load_latest_results() -> Dict[str, Any]:
    """Load the most recent comprehensive ScrapeGraph results file."""
    results_dir = ".."
    files = [f for f in os.listdir(results_dir) if f.startswith("comprehensive_scrapegraph_results_") and f.endswith(".json")]
    
    if not files:
        print("❌ No comprehensive ScrapeGraph results found!")
        return {}
    
    # Get the most recent file
    latest_file = sorted(files)[-1]
    file_path = os.path.join(results_dir, latest_file)
    
    print(f"📁 Loading results from: {latest_file}")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def extract_event_data(result: Dict[str, Any]) -> Dict[str, Any]:
    """Extract event data from a result."""
    try:
        # Parse the content_preview JSON to get actual event data
        content_preview = result.get("content_preview", "{}")
        import json
        content_data = json.loads(content_preview)
        
        # Extract from the content structure
        content = content_data.get("content", {})
        
        return {
            "url": result.get("url", ""),
            "platform": result.get("platform", ""),
            "category": result.get("category", ""),
            "date": content.get("date", "NA"),
            "time": content.get("time", "NA"),
            "location": content.get("location", "NA"),
            "description": content.get("description", "NA"),
            "title": content.get("title", "NA")
        }
    except:
        return {}

def is_future_event(date_str: str) -> bool:
    """Check if an event is in the future (July 2025 onwards)."""
    if date_str == "NA" or not date_str:
        return False
    
    # Check for 2025 dates
    if "2025" in date_str:
        return True
    
    # Check for July onwards dates without year
    future_months = ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    for month in future_months:
        if month in date_str:
            return True
    
    return False

def has_rich_data(event: Dict[str, Any]) -> bool:
    """Check if an event has rich data (not just NA values)."""
    rich_fields = ["date", "time", "location", "description"]
    return any(event.get(field, "NA") != "NA" for field in rich_fields)

def display_results():
    """Display the ScrapeGraph results in a readable format."""
    results = load_latest_results()
    
    if not results:
        return
    
    print("\n" + "="*80)
    print("🎯 COMPREHENSIVE SCRAPEGRAPH RESULTS ANALYSIS")
    print("="*80)
    
    # Extract all events from the structured_data_found section
    all_events = []
    structured_data = results.get("content_analysis", {}).get("structured_data_found", [])
    
    for result in structured_data:
        event = extract_event_data(result)
        if event:
            all_events.append(event)
    
    print(f"\n📊 Total Events Extracted: {len(all_events)}")
    
    # Filter future events
    future_events = [e for e in all_events if is_future_event(e["date"])]
    print(f"🔮 Future Events: {len(future_events)}")
    
    # Filter events with rich data
    rich_events = [e for e in all_events if has_rich_data(e)]
    print(f"💎 Events with Rich Data: {len(rich_events)}")
    
    # Future events with rich data
    future_rich_events = [e for e in future_events if has_rich_data(e)]
    print(f"⭐ Future Events with Rich Data: {len(future_rich_events)}")
    
    print("\n" + "-"*80)
    print("📋 ALL FUTURE EVENTS (BY DATE)")
    print("-"*80)
    
    # Group by date
    date_groups = {}
    for event in future_events:
        date = event["date"]
        if date not in date_groups:
            date_groups[date] = []
        date_groups[date].append(event)
    
    for date in sorted(date_groups.keys()):
        events = date_groups[date]
        print(f"\n📅 {date} ({len(events)} events):")
        for event in events:
            title = event.get('title', 'Untitled')
            platform = event['platform']
            has_data = "✅" if has_rich_data(event) else "❌"
            print(f"   {has_data} {title} ({platform})")
            if has_rich_data(event):
                print(f"      📍 {event['location']}")
                print(f"      🕐 {event['time']}")
    
    print("\n" + "-"*80)
    print("💎 EVENTS WITH RICH DATA (DETAILED)")
    print("-"*80)
    
    for i, event in enumerate(rich_events, 1):
        print(f"\n{i}. {event.get('title', 'Untitled Event')}")
        print(f"   📅 Date: {event['date']}")
        print(f"   🕐 Time: {event['time']}")
        print(f"   📍 Location: {event['location']}")
        print(f"   🏷️  Platform: {event['platform']}")
        print(f"   📝 Description: {event['description'][:150]}...")
        print(f"   🔗 URL: {event['url']}")
        print("-" * 60)
    
    print("\n" + "-"*80)
    print("🌟 PREMIUM FUTURE EVENTS WITH RICH DATA")
    print("-"*80)
    
    for i, event in enumerate(future_rich_events, 1):
        print(f"\n{i}. {event.get('title', 'Untitled Event')}")
        print(f"   📅 Date: {event['date']}")
        print(f"   🕐 Time: {event['time']}")
        print(f"   📍 Location: {event['location']}")
        print(f"   🏷️  Platform: {event['platform']}")
        print(f"   📝 Description: {event['description'][:100]}...")
        print(f"   🔗 URL: {event['url']}")
        print("-" * 60)
    
    print("\n" + "-"*80)
    print("📈 PLATFORM BREAKDOWN")
    print("-"*80)
    
    platform_counts = {}
    for event in all_events:
        platform = event['platform']
        platform_counts[platform] = platform_counts.get(platform, 0) + 1
    
    for platform, count in sorted(platform_counts.items()):
        print(f"   {platform}: {count} events")
    
    print("\n" + "-"*80)
    print("🎯 SUMMARY")
    print("-"*80)
    print(f"✅ Total Events Processed: {len(all_events)}")
    print(f"🔮 Future Events Found: {len(future_events)}")
    print(f"💎 Rich Data Events: {len(rich_events)}")
    print(f"⭐ Premium Future Events: {len(future_rich_events)}")
    print(f"📱 Platforms Covered: {len(platform_counts)}")
    
    # Show some example URLs for verification
    print(f"\n🔗 Sample URLs Tested:")
    sample_urls = [e['url'] for e in all_events[:5]]
    for url in sample_urls:
        print(f"   • {url}")

if __name__ == "__main__":
    display_results() 