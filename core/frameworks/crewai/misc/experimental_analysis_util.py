import json
import re
from datetime import datetime
from urllib.parse import urlparse
from collections import Counter

def load_results(filename):
    """Load Serper results from JSON file"""
    with open(filename, 'r') as f:
        return json.load(f)

def extract_domain(url):
    """Extract domain from URL"""
    try:
        return urlparse(url).netloc
    except:
        return url

def extract_date_from_text(text):
    """Extract dates from text using regex patterns"""
    if not text:
        return None
    
    # Simple patterns for dates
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

def analyze_results(results):
    """Simple analysis of Serper results"""
    
    total_results = len(results)
    future_events = 0
    useful_snippets = 0
    unique_domains = set()
    platform_counts = Counter()
    search_term_counts = Counter()
    
    # Analyze each result
    for result in results:
        search_term = result.get('search_term', 'Unknown')
        title = result.get('title', '')
        snippet = result.get('snippet', '')
        url = result.get('link', '')
        
        # Count search terms
        search_term_counts[search_term] += 1
        
        # Extract domain
        domain = extract_domain(url)
        unique_domains.add(domain)
        
        # Check for future dates
        date_in_title = extract_date_from_text(title)
        date_in_snippet = extract_date_from_text(snippet)
        
        if date_in_title or date_in_snippet:
            future_events += 1
        
        # Check snippet usefulness
        if 'event' in snippet.lower() or 'meetup' in snippet.lower() or date_in_snippet:
            useful_snippets += 1
        
        # Track platforms
        if 'eventbrite' in domain:
            platform_counts['Eventbrite'] += 1
        elif 'meetup' in domain:
            platform_counts['Meetup'] += 1
        elif 'lu.ma' in domain:
            platform_counts['Lu.ma'] += 1
        else:
            platform_counts['Other'] += 1
    
    # Calculate basic metrics
    unique_urls = len(set(r['link'] for r in results))
    deduplication_rate = unique_urls / total_results if total_results > 0 else 0
    
    return {
        'total_results': total_results,
        'unique_urls': unique_urls,
        'deduplication_rate': deduplication_rate,
        'future_events': future_events,
        'useful_snippets': useful_snippets,
        'unique_domains': len(unique_domains),
        'platform_distribution': dict(platform_counts),
        'search_term_counts': dict(search_term_counts)
    }

def save_analysis(analysis, filename=None):
    """Save analysis results to JSON file"""
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"crew_core/experimental_analysis_{timestamp}.json"
    
    with open(filename, 'w') as f:
        json.dump(analysis, f, indent=2)
    
    print(f"Analysis saved to: {filename}")
    return filename

def print_summary(analysis):
    """Print simple summary"""
    print("\n=== EXPERIMENTAL SEARCH ANALYSIS ===")
    print(f"Total Results: {analysis['total_results']}")
    print(f"Unique URLs: {analysis['unique_urls']}")
    print(f"Deduplication Rate: {analysis['deduplication_rate']:.1%}")
    print(f"Future Events: {analysis['future_events']}")
    print(f"Useful Snippets: {analysis['useful_snippets']}")
    print(f"Unique Domains: {analysis['unique_domains']}")
    
    print(f"\nPlatform Distribution:")
    for platform, count in analysis['platform_distribution'].items():
        print(f"  {platform}: {count}")
    
    print(f"\nTop Search Terms:")
    for term, count in sorted(analysis['search_term_counts'].items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"  {term}: {count}")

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
    analysis = analyze_results(results)
    
    save_analysis(analysis)
    print_summary(analysis)

if __name__ == "__main__":
    main() 