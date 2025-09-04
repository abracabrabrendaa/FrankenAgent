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

def analyze_cumulative_results():
    """Analyze all results from both V1 and V2"""
    
    # Load both result sets
    import glob
    
    v1_files = glob.glob("crew_core/experimental_serper_results_*.json")
    v2_files = glob.glob("crew_core/experimental_serper_results_v2_*.json")
    
    # Exclude V2 files from V1 list
    v1_files = [f for f in v1_files if 'v2' not in f]
    
    if not v1_files or not v2_files:
        print("Missing result files. Run both V1 and V2 workflows first.")
        return
    
    v1_file = max(v1_files)
    v2_file = max(v2_files)
    
    print(f"Loading V1: {v1_file}")
    print(f"Loading V2: {v2_file}")
    
    v1_results = load_results(v1_file)
    v2_results = load_results(v2_file)
    
    # Combine all results
    all_results = v1_results + v2_results
    
    # Analysis variables
    all_events = []
    events_with_dates = []
    events_with_future_dates = []
    events_with_july_22_forward = []
    domains = Counter()
    urls = Counter()
    search_term_performance = {}
    
    # Track all URLs for duplicate analysis
    all_urls = []
    
    for result in all_results:
        title = result.get('title', '')
        snippet = result.get('snippet', '')
        url = result.get('link', '')
        search_term = result.get('search_term', '')
        
        # Track URL
        all_urls.append(url)
        urls[url] += 1
        
        # Extract domain
        domain = extract_domain(url)
        domains[domain] += 1
        
        # Initialize search term performance if not exists
        if search_term not in search_term_performance:
            search_term_performance[search_term] = {
                'total': 0,
                'events': 0,
                'events_with_dates': 0,
                'events_with_future_dates': 0,
                'events_with_july_22_forward': 0,
                'unique_domains': set(),
                'unique_urls': set(),
                'duplicate_urls': 0
            }
        
        # Update search term performance
        search_term_performance[search_term]['total'] += 1
        search_term_performance[search_term]['unique_domains'].add(domain)
        search_term_performance[search_term]['unique_urls'].add(url)
        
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
                'snippet': snippet,
                'is_future': date is not None,
                'is_july_22_forward': is_july_22_forward(date) if date else False
            }
            
            all_events.append(event_data)
            
            if date:
                events_with_dates.append(event_data)
                search_term_performance[search_term]['events_with_dates'] += 1
                search_term_performance[search_term]['events_with_future_dates'] += 1
                
                if is_july_22_forward(date):
                    events_with_july_22_forward.append(event_data)
                    search_term_performance[search_term]['events_with_july_22_forward'] += 1
    
    # Calculate duplicates
    duplicate_urls = [url for url, count in urls.items() if count > 1]
    unique_urls = list(urls.keys())
    
    # Update search term performance with duplicate counts
    for search_term in search_term_performance:
        search_term_performance[search_term]['duplicate_urls'] = sum(
            1 for url in all_urls if urls[url] > 1 and 
            any(r['search_term'] == search_term and r['link'] == url for r in all_results)
        )
        search_term_performance[search_term]['unique_domains'] = len(search_term_performance[search_term]['unique_domains'])
        search_term_performance[search_term]['unique_urls'] = len(search_term_performance[search_term]['unique_urls'])
    
    # Find high-value domains (sites with multiple events)
    high_value_domains = {domain: count for domain, count in domains.items() if count >= 2}
    
    return {
        'summary': {
            'total_results': len(all_results),
            'total_events': len(all_events),
            'events_with_dates': len(events_with_dates),
            'events_with_future_dates': len(events_with_future_dates),
            'events_with_july_22_forward': len(events_with_july_22_forward),
            'unique_urls': len(unique_urls),
            'duplicate_urls': len(duplicate_urls),
            'unique_domains': len(domains),
            'high_value_domains': len(high_value_domains)
        },
        'all_events': all_events,
        'events_with_dates': events_with_dates,
        'events_with_future_dates': events_with_future_dates,
        'events_with_july_22_forward': events_with_july_22_forward,
        'search_term_performance': dict(search_term_performance),
        'domains': dict(domains),
        'urls': dict(urls),
        'high_value_domains': high_value_domains,
        'duplicate_urls': duplicate_urls,
        'unique_urls': unique_urls
    }

def print_cumulative_analysis(analysis):
    """Print comprehensive cumulative analysis"""
    
    print("\n" + "="*100)
    print("CUMULATIVE ANALYSIS - ALL 500 RESULTS (V1 + V2)")
    print("="*100)
    
    summary = analysis['summary']
    print(f"\n📊 CUMULATIVE SUMMARY:")
    print(f"   Total Results: {summary['total_results']}")
    print(f"   Total Events: {summary['total_events']} ({summary['total_events']/summary['total_results']*100:.1f}%)")
    print(f"   Events with Dates: {summary['events_with_dates']}")
    print(f"   Events with Future Dates: {summary['events_with_future_dates']}")
    print(f"   Events July 22+ Forward: {summary['events_with_july_22_forward']}")
    print(f"   Unique URLs: {summary['unique_urls']}")
    print(f"   Duplicate URLs: {summary['duplicate_urls']}")
    print(f"   Deduplication Rate: {summary['unique_urls']/summary['total_results']*100:.1f}%")
    print(f"   Unique Domains: {summary['unique_domains']}")
    print(f"   High-Value Domains: {summary['high_value_domains']}")
    
    print(f"\n🔍 ALL SEARCH TERMS RANKED BY TOTAL RESULTS:")
    print(f"{'Rank':<4} {'Search Term':<40} {'Total':<6} {'Events':<7} {'Dates':<6} {'Future':<7} {'July22+':<8} {'Unique':<7} {'Dups':<5}")
    print("-" * 100)
    
    # Sort by total results
    sorted_terms = sorted(analysis['search_term_performance'].items(), 
                         key=lambda x: x[1]['total'], reverse=True)
    
    for rank, (term, data) in enumerate(sorted_terms, 1):
        print(f"{rank:<4} {term[:39]:<40} {data['total']:<6} {data['events']:<7} {data['events_with_dates']:<6} {data['events_with_future_dates']:<7} {data['events_with_july_22_forward']:<8} {data['unique_urls']:<7} {data['duplicate_urls']:<5}")
    
    print(f"\n🏆 SEARCH TERMS RANKED BY UNIQUE RESULTS:")
    print(f"{'Rank':<4} {'Search Term':<40} {'Unique':<7} {'Total':<6} {'Ratio':<6}")
    print("-" * 70)
    
    # Sort by unique URLs
    sorted_unique = sorted(analysis['search_term_performance'].items(), 
                          key=lambda x: x[1]['unique_urls'], reverse=True)
    
    for rank, (term, data) in enumerate(sorted_unique, 1):
        ratio = data['unique_urls'] / data['total'] * 100 if data['total'] > 0 else 0
        print(f"{rank:<4} {term[:39]:<40} {data['unique_urls']:<7} {data['total']:<6} {ratio:<6.1f}%")
    
    print(f"\n🏢 TOP DOMAINS BY EVENT COUNT:")
    for domain, count in sorted(analysis['domains'].items(), key=lambda x: x[1], reverse=True)[:20]:
        print(f"   {domain}: {count} events")
    
    print(f"\n🔗 TOP URLs BY DUPLICATE COUNT:")
    for url, count in sorted(analysis['urls'].items(), key=lambda x: x[1], reverse=True)[:10]:
        if count > 1:
            print(f"   {url}: {count} times")
    
    print(f"\n📅 ALL EVENTS WITH JULY 22+ DATES:")
    for i, event in enumerate(analysis['events_with_july_22_forward'], 1):
        print(f"   {i:2d}. {event['title']}")
        print(f"       Date: {event['date']}")
        print(f"       URL: {event['url']}")
        print(f"       Domain: {event['domain']}")
        print(f"       Search Term: {event['search_term']}")
        print()
    
    print(f"\n📊 DEDUPLICATION ANALYSIS:")
    print(f"   Total URLs: {summary['total_results']}")
    print(f"   Unique URLs: {summary['unique_urls']}")
    print(f"   Duplicate URLs: {summary['duplicate_urls']}")
    print(f"   Deduplication Rate: {summary['unique_urls']/summary['total_results']*100:.1f}%")
    
    # Show which search terms found the most duplicates
    print(f"\n🔄 SEARCH TERMS WITH MOST DUPLICATES:")
    sorted_dups = sorted(analysis['search_term_performance'].items(), 
                        key=lambda x: x[1]['duplicate_urls'], reverse=True)[:10]
    for term, data in sorted_dups:
        print(f"   {term}: {data['duplicate_urls']} duplicates")

def save_cumulative_analysis(analysis, filename=None):
    """Save cumulative analysis to JSON file"""
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"crew_core/cumulative_analysis_{timestamp}.json"
    
    with open(filename, 'w') as f:
        json.dump(analysis, f, indent=2)
    
    print(f"Cumulative analysis saved to: {filename}")
    return filename

def main():
    """Main analysis execution"""
    analysis = analyze_cumulative_results()
    
    save_cumulative_analysis(analysis)
    print_cumulative_analysis(analysis)

if __name__ == "__main__":
    main() 