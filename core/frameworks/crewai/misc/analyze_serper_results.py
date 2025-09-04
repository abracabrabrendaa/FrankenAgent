#!/usr/bin/env python3

import json
from collections import Counter
from urllib.parse import urlparse

def analyze_serper_results():
    """Analyze Serper results for patterns, duplicates, and structure"""
    
    # Load the latest results file
    with open('crew_core/serper_test_results_20250722_113939.json', 'r') as f:
        data = json.load(f)
    
    all_urls = []
    all_domains = []
    all_titles = []
    all_snippets = []
    
    print("🔍 ANALYZING SERPER RESULTS")
    print("=" * 50)
    
    # Extract all URLs and analyze
    for search_term, result_data in data.items():
        if 'raw_result' in result_data and 'organic' in result_data['raw_result']:
            organic_results = result_data['raw_result']['organic']
            
            for result in organic_results:
                url = result.get('link', '')
                title = result.get('title', '')
                snippet = result.get('snippet', '')
                position = result.get('position', 0)
                
                all_urls.append(url)
                all_titles.append(title)
                all_snippets.append(snippet)
                
                # Extract domain
                try:
                    domain = urlparse(url).netloc
                    all_domains.append(domain)
                except:
                    all_domains.append('unknown')
    
    print(f"📊 TOTAL RESULTS: {len(all_urls)}")
    print(f"📊 UNIQUE URLS: {len(set(all_urls))}")
    print(f"📊 DUPLICATE URLS: {len(all_urls) - len(set(all_urls))}")
    
    # Domain analysis
    domain_counts = Counter(all_domains)
    print(f"\n🌐 TOP DOMAINS:")
    for domain, count in domain_counts.most_common(10):
        print(f"   {domain}: {count} results")
    
    # Duplicate analysis
    url_counts = Counter(all_urls)
    duplicates = {url: count for url, count in url_counts.items() if count > 1}
    
    if duplicates:
        print(f"\n🔄 DUPLICATE URLS FOUND:")
        for url, count in duplicates.items():
            print(f"   {url} (appears {count} times)")
    else:
        print(f"\n✅ NO DUPLICATE URLS FOUND")
    
    # Field structure analysis
    print(f"\n📋 FIELD STRUCTURE ANALYSIS:")
    sample_result = data[list(data.keys())[0]]['raw_result']['organic'][0]
    print(f"   Available fields: {list(sample_result.keys())}")
    
    # URL pattern analysis
    eventbrite_urls = [url for url in all_urls if 'eventbrite' in url]
    meetup_urls = [url for url in all_urls if 'meetup' in url]
    luma_urls = [url for url in all_urls if 'lu.ma' in url]
    
    print(f"\n🎫 EVENT PLATFORM URLS:")
    print(f"   Eventbrite: {len(eventbrite_urls)} URLs")
    print(f"   Meetup: {len(meetup_urls)} URLs")
    print(f"   Lu.ma: {len(luma_urls)} URLs")
    print(f"   Total event platform URLs: {len(eventbrite_urls) + len(meetup_urls) + len(luma_urls)}")
    
    # Non-event URL analysis
    job_urls = [url for url in all_urls if 'indeed' in url or 'jobs' in url]
    company_urls = [url for url in all_urls if any(x in url for x in ['company', 'about', 'contact', 'services'])]
    
    print(f"\n🚫 NON-EVENT URLS:")
    print(f"   Job sites: {len(job_urls)} URLs")
    print(f"   Company pages: {len(company_urls)} URLs")
    
    # Snippet analysis
    snippets_with_dates = [s for s in all_snippets if any(month in s.lower() for month in ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'])]
    print(f"\n📅 SNIPPETS WITH DATES: {len(snippets_with_dates)}")
    
    return {
        'total_urls': len(all_urls),
        'unique_urls': len(set(all_urls)),
        'duplicates': len(duplicates),
        'event_platform_urls': len(eventbrite_urls) + len(meetup_urls) + len(luma_urls),
        'job_urls': len(job_urls),
        'company_urls': len(company_urls)
    }

if __name__ == "__main__":
    analyze_serper_results() 