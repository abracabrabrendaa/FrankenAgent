import json
import re
from datetime import datetime
from urllib.parse import urlparse
from collections import Counter, defaultdict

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
        r'\b(?:summer|fall|autumn)\s+2025\b',
        r'\b(?:Jan|Feb|Mar|Apr|May|Jun)[a-z]*\s+\d{1,2},?\s+2025\b',
        r'\b(?:January|February|March|April|May|June)\s+\d{1,2},?\s+2025\b'
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            return matches[0]
    
    return None

def extract_domain(url):
    """Extract domain from URL"""
    try:
        return urlparse(url).netloc
    except:
        return url

def analyze_useful_snippets(results):
    """Deep analysis of useful snippets"""
    
    useful_results = []
    future_events = []
    event_types = Counter()
    domains = Counter()
    search_terms = Counter()
    geographic_coverage = Counter()
    
    # Filter for useful snippets
    for result in results:
        title = result.get('title', '')
        snippet = result.get('snippet', '')
        url = result.get('link', '')
        search_term = result.get('search_term', '')
        
        # Check if it's useful (has event/meetup keywords or dates)
        is_useful = (
            'event' in snippet.lower() or 
            'meetup' in snippet.lower() or 
            'networking' in snippet.lower() or
            'pitch' in snippet.lower() or
            'conference' in snippet.lower() or
            'summit' in snippet.lower() or
            extract_date_from_text(snippet) is not None
        )
        
        if is_useful:
            useful_results.append(result)
            
            # Extract domain
            domain = extract_domain(url)
            domains[domain] += 1
            
            # Track search term
            search_terms[search_term] += 1
            
            # Check for future dates
            date_in_title = extract_date_from_text(title)
            date_in_snippet = extract_date_from_text(snippet)
            
            if date_in_title or date_in_snippet:
                future_events.append({
                    'title': title,
                    'url': url,
                    'date': date_in_title or date_in_snippet,
                    'search_term': search_term,
                    'domain': domain
                })
            
            # Categorize event types
            text = f"{title} {snippet}".lower()
            if 'pitch' in text:
                event_types['Pitch Events'] += 1
            if 'networking' in text:
                event_types['Networking'] += 1
            if 'conference' in text:
                event_types['Conferences'] += 1
            if 'summit' in text:
                event_types['Summits'] += 1
            if 'accelerator' in text:
                event_types['Accelerators'] += 1
            if 'investor' in text:
                event_types['Investor Events'] += 1
            if 'startup' in text:
                event_types['Startup Events'] += 1
            if 'ai' in text or 'artificial intelligence' in text:
                event_types['AI Events'] += 1
            
            # Geographic coverage
            if 'toronto' in text:
                geographic_coverage['Toronto'] += 1
            if 'mississauga' in text:
                geographic_coverage['Mississauga'] += 1
            if 'oakville' in text:
                geographic_coverage['Oakville'] += 1
            if 'gta' in text:
                geographic_coverage['GTA'] += 1
    
    return {
        'useful_results': useful_results,
        'future_events': future_events,
        'event_types': dict(event_types),
        'domains': dict(domains),
        'search_terms': dict(search_terms),
        'geographic_coverage': dict(geographic_coverage),
        'summary': {
            'total_useful': len(useful_results),
            'future_events_count': len(future_events),
            'unique_domains': len(domains),
            'top_domains': dict(domains.most_common(10)),
            'top_search_terms': dict(search_terms.most_common(10))
        }
    }

def print_detailed_analysis(analysis):
    """Print detailed analysis results"""
    
    print("\n" + "="*60)
    print("DEEP ANALYSIS OF USEFUL SNIPPETS")
    print("="*60)
    
    summary = analysis['summary']
    print(f"\n📊 SUMMARY:")
    print(f"   Total Useful Results: {summary['total_useful']}")
    print(f"   Future Events Found: {summary['future_events_count']}")
    print(f"   Unique Domains: {summary['unique_domains']}")
    
    print(f"\n🏢 TOP DOMAINS:")
    for domain, count in summary['top_domains'].items():
        print(f"   {domain}: {count}")
    
    print(f"\n🔍 TOP SEARCH TERMS:")
    for term, count in summary['top_search_terms'].items():
        print(f"   {term}: {count}")
    
    print(f"\n📅 EVENT TYPES:")
    for event_type, count in analysis['event_types'].items():
        print(f"   {event_type}: {count}")
    
    print(f"\n🌍 GEOGRAPHIC COVERAGE:")
    for location, count in analysis['geographic_coverage'].items():
        print(f"   {location}: {count}")
    
    print(f"\n🎯 FUTURE EVENTS (July 2025+):")
    for i, event in enumerate(analysis['future_events'][:15], 1):
        print(f"   {i}. {event['title']}")
        print(f"      Date: {event['date']}")
        print(f"      Domain: {event['domain']}")
        print(f"      Search Term: {event['search_term']}")
        print()

def save_detailed_analysis(analysis, filename=None):
    """Save detailed analysis to JSON file"""
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"crew_core/deep_analysis_{timestamp}.json"
    
    with open(filename, 'w') as f:
        json.dump(analysis, f, indent=2)
    
    print(f"Detailed analysis saved to: {filename}")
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
    analysis = analyze_useful_snippets(results)
    
    save_detailed_analysis(analysis)
    print_detailed_analysis(analysis)

if __name__ == "__main__":
    main() 