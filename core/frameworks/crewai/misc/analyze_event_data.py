#!/usr/bin/env python3

import json
import re
from datetime import datetime, date
from collections import Counter
import glob

def extract_date_from_text(text):
    """Extract dates from text using various patterns"""
    if not text:
        return None
    
    # Common date patterns
    patterns = [
        r'(\w+ \d{1,2},? \d{4})',  # "January 15, 2025"
        r'(\d{1,2}/\d{1,2}/\d{4})',  # "01/15/2025"
        r'(\d{1,2}-\d{1,2}-\d{4})',  # "01-15-2025"
        r'(\w+ \d{1,2}, \d{4})',  # "Jan 15, 2025"
        r'(\d{4}-\d{2}-\d{2})',  # "2025-01-15"
        r'(\w+ \d{1,2})',  # "January 15" (current year assumed)
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1)
    
    return None

def is_past_date(date_str):
    """Check if a date string is in the past"""
    if not date_str:
        return False
    
    try:
        # Try to parse various date formats
        for fmt in ['%B %d, %Y', '%B %d %Y', '%m/%d/%Y', '%m-%d-%Y', '%Y-%m-%d', '%B %d']:
            try:
                parsed_date = datetime.strptime(date_str, fmt)
                if fmt == '%B %d':  # Add current year
                    parsed_date = parsed_date.replace(year=datetime.now().year)
                return parsed_date.date() < date.today()
            except:
                continue
    except:
        pass
    
    return False

def analyze_event_data():
    """Analyze the actual event data from Serper results"""
    
    # Load the latest result file
    result_files = glob.glob('crew_core/serper_test_results_*.json')
    latest_file = max(result_files)  # Get most recent
    
    print("ANALYZING EVENT DATA")
    print("=" * 60)
    print(f"Using: {latest_file}")
    
    with open(latest_file, 'r') as f:
        data = json.load(f)
    
    events = []
    past_events = []
    future_events = []
    no_date_events = []
    
    # Event type keywords
    event_types = {
        'networking': ['networking', 'mixer', 'social', 'meetup'],
        'conference': ['conference', 'summit', 'symposium', 'convention'],
        'workshop': ['workshop', 'training', 'class', 'seminar'],
        'pitch': ['pitch', 'competition', 'demo day', 'pitchfest'],
        'accelerator': ['accelerator', 'incubator', 'program'],
        'webinar': ['webinar', 'virtual', 'online']
    }
    
    # Extract event data
    for search_term, result_data in data.items():
        if 'raw_result' in result_data and 'organic' in result_data['raw_result']:
            organic_results = result_data['raw_result']['organic']
            
            for result in organic_results:
                title = result.get('title', '')
                snippet = result.get('snippet', '')
                url = result.get('link', '')
                
                # Combine title and snippet for analysis
                full_text = f"{title} {snippet}".lower()
                
                # Extract date
                date_str = extract_date_from_text(f"{title} {snippet}")
                
                # Determine event type
                event_type = 'other'
                for type_name, keywords in event_types.items():
                    if any(keyword in full_text for keyword in keywords):
                        event_type = type_name
                        break
                
                # Check if it's an event platform
                is_event_platform = any(platform in url for platform in ['eventbrite', 'meetup', 'lu.ma'])
                
                # Check if it's a specific event (not directory)
                is_specific_event = any(keyword in url for keyword in ['/e/', '/events/', 'tickets-', 'event-'])
                
                event_data = {
                    'title': title,
                    'url': url,
                    'snippet': snippet,
                    'date_str': date_str,
                    'event_type': event_type,
                    'is_event_platform': is_event_platform,
                    'is_specific_event': is_specific_event,
                    'search_term': search_term
                }
                
                events.append(event_data)
                
                # Categorize by date
                if date_str:
                    if is_past_date(date_str):
                        past_events.append(event_data)
                    else:
                        future_events.append(event_data)
                else:
                    no_date_events.append(event_data)
    
    print(f"TOTAL EVENTS ANALYZED: {len(events)}")
    print(f"EVENTS WITH DATES: {len(past_events) + len(future_events)}")
    print(f"PAST EVENTS: {len(past_events)}")
    print(f"FUTURE EVENTS: {len(future_events)}")
    print(f"NO DATE EVENTS: {len(no_date_events)}")
    
    # Event type analysis
    event_type_counts = Counter([e['event_type'] for e in events])
    print(f"\nEVENT TYPE BREAKDOWN:")
    for event_type, count in event_type_counts.most_common():
        print(f"   {event_type}: {count} events")
    
    # Event platform analysis
    event_platform_events = [e for e in events if e['is_event_platform']]
    specific_events = [e for e in events if e['is_specific_event']]
    
    print(f"\nEVENT PLATFORM ANALYSIS:")
    print(f"   Event platform URLs: {len(event_platform_events)}")
    print(f"   Specific event URLs: {len(specific_events)}")
    print(f"   Directory/listing URLs: {len(event_platform_events) - len(specific_events)}")
    
    # Future events analysis
    if future_events:
        print(f"\nFUTURE EVENTS ANALYSIS:")
        future_event_types = Counter([e['event_type'] for e in future_events])
        for event_type, count in future_event_types.most_common():
            print(f"   {event_type}: {count} events")
        
        # Show some future event examples
        print(f"\nFUTURE EVENT EXAMPLES:")
        for i, event in enumerate(future_events[:5]):
            print(f"   {i+1}. {event['title']}")
            print(f"      Date: {event['date_str']}")
            print(f"      Type: {event['event_type']}")
            print(f"      URL: {event['url']}")
            print()
    
    # Search term effectiveness
    search_term_counts = Counter([e['search_term'] for e in events])
    print(f"\nSEARCH TERM EFFECTIVENESS:")
    print("Top search terms by event count:")
    for search_term, count in search_term_counts.most_common(10):
        print(f"   {search_term}: {count} events")
    
    # Quality analysis
    high_quality_events = [e for e in events if e['is_specific_event'] and e['date_str'] and not is_past_date(e['date_str'])]
    print(f"\nHIGH QUALITY EVENTS:")
    print(f"   Specific events with future dates: {len(high_quality_events)}")
    
    return {
        'total_events': len(events),
        'past_events': len(past_events),
        'future_events': len(future_events),
        'no_date_events': len(no_date_events),
        'specific_events': len(specific_events),
        'high_quality_events': len(high_quality_events)
    }

if __name__ == "__main__":
    analyze_event_data() 