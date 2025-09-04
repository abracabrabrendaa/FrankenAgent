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
        r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+2025\b',
        r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+2025\b',
        r'\b(?:Q3|Q4)\s+2025\b',
        r'\b(?:summer|fall|autumn)\s+2025\b'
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

def is_event_content(result):
    """Check if result contains event-related content"""
    title = result.get('title', '')
    snippet = result.get('snippet', '')
    text = f"{title} {snippet}".lower()
    
    event_keywords = ['event', 'meetup', 'networking', 'conference', 'summit', 'pitch', 'accelerator', 'workshop', 'seminar']
    return any(keyword in text for keyword in event_keywords)

def analyze_comprehensive(results):
    """Comprehensive analysis with actionable insights"""
    
    # Track everything
    all_events = []
    events_with_dates = []
    events_without_dates = []
    domains = Counter()
    search_term_performance = {}
    
    # Track URLs for duplicate detection
    all_urls = []
    
    for result in results:
        title = result.get('title', '')
        snippet = result.get('snippet', '')
        url = result.get('link', '')
        search_term = result.get('search_term', '')
        
        # Track URL for duplicates
        all_urls.append(url)
        
        # Extract domain
        domain = extract_domain(url)
        domains[domain] += 1
        
        # Initialize search term performance if not exists
        if search_term not in search_term_performance:
            search_term_performance[search_term] = {
                'total': 0,
                'events': 0,
                'events_with_dates': 0,
                'unique_domains': set(),
                'duplicate_urls': 0
            }
        
        # Update search term performance
        search_term_performance[search_term]['total'] += 1
        search_term_performance[search_term]['unique_domains'].add(domain)
        
        # Check if it's event content
        if is_event_content(result):
            search_term_performance[search_term]['events'] += 1
            
            # Extract date
            date_in_title = extract_date_from_text(title)
            date_in_snippet = extract_date_from_text(snippet)
            date = date_in_title or date_in_snippet
            
            event_data = {
                'title': title,
                'url': url,
                'domain': domain,
                'search_term': search_term,
                'date': date,
                'snippet': snippet
            }
            
            all_events.append(event_data)
            
            if date:
                events_with_dates.append(event_data)
                search_term_performance[search_term]['events_with_dates'] += 1
            else:
                events_without_dates.append(event_data)
    
    # Calculate duplicates
    url_counts = Counter(all_urls)
    duplicate_urls = [url for url, count in url_counts.items() if count > 1]
    
    # Update search term performance with duplicate counts
    for search_term in search_term_performance:
        search_term_performance[search_term]['duplicate_urls'] = sum(
            1 for url in all_urls if url_counts[url] > 1 and 
            any(r['search_term'] == search_term and r['link'] == url for r in results)
        )
        search_term_performance[search_term]['unique_domains'] = len(search_term_performance[search_term]['unique_domains'])
    
    # Find high-value domains (sites with multiple events)
    high_value_domains = {domain: count for domain, count in domains.items() if count >= 2}
    
    return {
        'summary': {
            'total_results': len(results),
            'total_events': len(all_events),
            'events_with_dates': len(events_with_dates),
            'events_without_dates': len(events_without_dates),
            'unique_domains': len(domains),
            'duplicate_urls': len(duplicate_urls),
            'high_value_domains': len(high_value_domains)
        },
        'all_events': all_events,
        'events_with_dates': events_with_dates,
        'events_without_dates': events_without_dates,
        'search_term_performance': dict(search_term_performance),
        'domains': dict(domains),
        'high_value_domains': high_value_domains,
        'duplicate_urls': duplicate_urls
    }

def print_comprehensive_analysis(analysis):
    """Print comprehensive analysis with actionable insights"""
    
    print("\n" + "="*80)
    print("COMPREHENSIVE ACTIONABLE ANALYSIS")
    print("="*80)
    
    summary = analysis['summary']
    print(f"\n📊 SUMMARY:")
    print(f"   Total Results: {summary['total_results']}")
    print(f"   Total Events: {summary['total_events']} ({summary['total_events']/summary['total_results']*100:.1f}%)")
    print(f"   Events with Dates: {summary['events_with_dates']}")
    print(f"   Events without Dates: {summary['events_without_dates']}")
    print(f"   Unique Domains: {summary['unique_domains']}")
    print(f"   Duplicate URLs: {summary['duplicate_urls']}")
    print(f"   High-Value Domains: {summary['high_value_domains']}")
    
    print(f"\n🔍 SEARCH TERM PERFORMANCE:")
    print(f"{'Search Term':<40} {'Total':<6} {'Events':<7} {'Dates':<6} {'Domains':<8} {'Dups':<5}")
    print("-" * 80)
    
    for term, data in sorted(analysis['search_term_performance'].items(), 
                           key=lambda x: x[1]['events'], reverse=True):
        print(f"{term[:39]:<40} {data['total']:<6} {data['events']:<7} {data['events_with_dates']:<6} {data['unique_domains']:<8} {data['duplicate_urls']:<5}")
    
    print(f"\n🏢 HIGH-VALUE DOMAINS (2+ events):")
    for domain, count in sorted(analysis['high_value_domains'].items(), key=lambda x: x[1], reverse=True):
        print(f"   {domain}: {count} events")
    
    print(f"\n📅 ALL EVENTS WITH DATES:")
    for i, event in enumerate(analysis['events_with_dates'], 1):
        print(f"   {i:2d}. {event['title']}")
        print(f"       Date: {event['date']}")
        print(f"       URL: {event['url']}")
        print(f"       Domain: {event['domain']}")
        print(f"       Search Term: {event['search_term']}")
        print()
    
    print(f"\n🎯 EVENTS WITHOUT DATES (Need Scraping):")
    for i, event in enumerate(analysis['events_without_dates'][:20], 1):
        print(f"   {i:2d}. {event['title']}")
        print(f"       URL: {event['url']}")
        print(f"       Domain: {event['domain']}")
        print(f"       Search Term: {event['search_term']}")
        print()
    
    if len(analysis['events_without_dates']) > 20:
        print(f"   ... and {len(analysis['events_without_dates']) - 20} more events need scraping")

def save_comprehensive_analysis(analysis, filename=None):
    """Save comprehensive analysis to JSON file"""
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"crew_core/comprehensive_analysis_{timestamp}.json"
    
    with open(filename, 'w') as f:
        json.dump(analysis, f, indent=2)
    
    print(f"Comprehensive analysis saved to: {filename}")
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
    analysis = analyze_comprehensive(results)
    
    save_comprehensive_analysis(analysis)
    print_comprehensive_analysis(analysis)

if __name__ == "__main__":
    main() 