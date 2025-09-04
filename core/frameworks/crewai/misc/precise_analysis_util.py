import json
import re
from datetime import datetime
from urllib.parse import urlparse
from collections import Counter

def load_results(filename):
    """Load Serper results from JSON file"""
    with open(filename, 'r') as f:
        return json.load(f)

def extract_date_from_text(text):
    """Extract dates from text using regex patterns"""
    if not text:
        return None
    
    # Patterns for dates
    patterns = [
        r'\b(?:Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+2025\b',
        r'\b(?:July|August|September|October|November|December)\s+\d{1,2},?\s+2025\b',
        r'\b(?:Q3|Q4)\s+2025\b',
        r'\b(?:summer|fall|autumn)\s+2025\b'
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            return matches[0]
    
    return None

def is_july_22_forward(date_str):
    """Check if date is July 22, 2025 or later"""
    if not date_str:
        return False
    
    # Simple check for July 22+ dates
    if 'jul' in date_str.lower() or 'july' in date_str.lower():
        # Extract day number
        day_match = re.search(r'\b(\d{1,2})\b', date_str)
        if day_match:
            day = int(day_match.group(1))
            return day >= 22
    
    # August onwards
    if any(month in date_str.lower() for month in ['aug', 'august', 'sep', 'september', 'oct', 'october', 'nov', 'november', 'dec', 'december']):
        return True
    
    # Q3, Q4, summer, fall
    if any(period in date_str.lower() for period in ['q3', 'q4', 'summer', 'fall', 'autumn']):
        return True
    
    return False

def categorize_result_quality(result):
    """Categorize each result by quality"""
    title = result.get('title', '')
    snippet = result.get('snippet', '')
    url = result.get('link', '')
    
    text = f"{title} {snippet}".lower()
    
    # Check for event indicators
    event_keywords = ['event', 'meetup', 'networking', 'conference', 'summit', 'pitch', 'accelerator', 'workshop', 'seminar']
    has_event_keywords = any(keyword in text for keyword in event_keywords)
    
    # Check for date
    has_date = extract_date_from_text(text) is not None
    
    # Check for past events
    past_indicators = ['2024', '2023', '2022', '2021', '2020', 'past', 'previous', 'last year']
    is_past = any(indicator in text for indicator in past_indicators)
    
    # Check for non-event content
    non_event_indicators = ['job', 'career', 'hire', 'employment', 'blog', 'article', 'news', 'press release']
    is_non_event = any(indicator in text for indicator in non_event_indicators)
    
    # Categorize
    if is_past:
        return 'past_event'
    elif is_non_event:
        return 'non_event'
    elif has_date and has_event_keywords:
        return 'future_event_with_date'
    elif has_event_keywords:
        return 'event_no_date'
    elif has_date:
        return 'has_date_not_event'
    else:
        return 'other'

def analyze_250_results(results):
    """Precise analysis of all 250 results"""
    
    categories = Counter()
    july_22_forward_events = []
    future_events = []
    past_events = []
    non_events = []
    
    for result in results:
        title = result.get('title', '')
        snippet = result.get('snippet', '')
        url = result.get('link', '')
        search_term = result.get('search_term', '')
        
        # Categorize quality
        quality = categorize_result_quality(result)
        categories[quality] += 1
        
        # Check for July 22+ dates
        date_in_title = extract_date_from_text(title)
        date_in_snippet = extract_date_from_text(snippet)
        
        if date_in_title and is_july_22_forward(date_in_title):
            july_22_forward_events.append({
                'title': title,
                'url': url,
                'date': date_in_title,
                'search_term': search_term,
                'source': 'title'
            })
        
        if date_in_snippet and is_july_22_forward(date_in_snippet):
            july_22_forward_events.append({
                'title': title,
                'url': url,
                'date': date_in_snippet,
                'search_term': search_term,
                'source': 'snippet'
            })
        
        # Track all future events
        if date_in_title or date_in_snippet:
            future_events.append({
                'title': title,
                'url': url,
                'date': date_in_title or date_in_snippet,
                'search_term': search_term,
                'is_july_22_forward': is_july_22_forward(date_in_title or date_in_snippet)
            })
        
        # Store by category for detailed analysis
        if quality == 'past_event':
            past_events.append(result)
        elif quality == 'non_event':
            non_events.append(result)
    
    return {
        'total_results': len(results),
        'categories': dict(categories),
        'july_22_forward_count': len(july_22_forward_events),
        'july_22_forward_events': july_22_forward_events,
        'future_events_count': len(future_events),
        'future_events': future_events,
        'past_events_count': len(past_events),
        'non_events_count': len(non_events),
        'summary': {
            'good_event_results': categories['future_event_with_date'] + categories['event_no_date'],
            'future_events_with_dates': categories['future_event_with_date'],
            'events_without_dates': categories['event_no_date'],
            'past_events': categories['past_event'],
            'non_events': categories['non_event'],
            'other': categories['other']
        }
    }

def print_precise_analysis(analysis):
    """Print precise analysis results"""
    
    print("\n" + "="*70)
    print("PRECISE ANALYSIS OF 250 RESULTS")
    print("="*70)
    
    print(f"\n📊 TOTAL BREAKDOWN:")
    print(f"   Total Results: {analysis['total_results']}")
    
    summary = analysis['summary']
    print(f"\n🎯 QUALITY BREAKDOWN:")
    print(f"   Good Event Results: {summary['good_event_results']} ({summary['good_event_results']/analysis['total_results']*100:.1f}%)")
    print(f"     ├─ Future Events with Dates: {summary['future_events_with_dates']}")
    print(f"     └─ Events without Dates: {summary['events_without_dates']}")
    print(f"   Past Events: {summary['past_events']}")
    print(f"   Non-Events: {summary['non_events']}")
    print(f"   Other: {summary['other']}")
    
    print(f"\n📅 JULY 22, 2025 FORWARD:")
    print(f"   Events from July 22+ : {analysis['july_22_forward_count']}")
    print(f"   Total Future Events: {analysis['future_events_count']}")
    
    print(f"\n🎯 JULY 22+ EVENTS DETAIL:")
    for i, event in enumerate(analysis['july_22_forward_events'][:10], 1):
        print(f"   {i}. {event['title']}")
        print(f"      Date: {event['date']}")
        print(f"      Search Term: {event['search_term']}")
        print()
    
    if len(analysis['july_22_forward_events']) > 10:
        print(f"   ... and {len(analysis['july_22_forward_events']) - 10} more")

def save_precise_analysis(analysis, filename=None):
    """Save precise analysis to JSON file"""
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"crew_core/precise_analysis_{timestamp}.json"
    
    with open(filename, 'w') as f:
        json.dump(analysis, f, indent=2)
    
    print(f"Precise analysis saved to: {filename}")
    return filename

def main():
    """Main analysis execution"""
    import glob
    result_files = glob.glob("crew_core/experimental_serper_results_*.json")
    if not result_files:
        print("No result files found. Run the workflow first.")
        return
    
    latest_file = max(result_files)
    print(f"Analyzing: {latest_file}")
    
    results = load_results(latest_file)
    analysis = analyze_250_results(results)
    
    save_precise_analysis(analysis)
    print_precise_analysis(analysis)

if __name__ == "__main__":
    main() 