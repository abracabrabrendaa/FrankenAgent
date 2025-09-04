#!/usr/bin/env python3

import json
import glob
from collections import Counter
from urllib.parse import urlparse

def analyze_multiple_runs():
    """Analyze multiple Serper test runs for patterns and consistency"""
    
    # Find all test result files
    result_files = glob.glob('crew_core/serper_test_results_*.json')
    result_files.sort()  # Sort by timestamp
    
    print("🔍 ANALYZING MULTIPLE SERPER RUNS")
    print("=" * 60)
    print(f"📁 Found {len(result_files)} result files:")
    for f in result_files:
        print(f"   {f}")
    
    all_urls = []
    all_domains = []
    all_search_terms = []
    run_stats = []
    
    # Analyze each run
    for i, filename in enumerate(result_files, 1):
        print(f"\n📊 RUN {i}: {filename}")
        print("-" * 40)
        
        with open(filename, 'r') as f:
            data = json.load(f)
        
        run_urls = []
        run_domains = []
        run_search_terms = list(data.keys())
        
        # Extract URLs from this run
        for search_term, result_data in data.items():
            if 'raw_result' in result_data and 'organic' in result_data['raw_result']:
                organic_results = result_data['raw_result']['organic']
                
                for result in organic_results:
                    url = result.get('link', '')
                    run_urls.append(url)
                    all_urls.append(url)
                    
                    # Extract domain
                    try:
                        domain = urlparse(url).netloc
                        run_domains.append(domain)
                        all_domains.append(domain)
                    except:
                        run_domains.append('unknown')
                        all_domains.append('unknown')
        
        # Run statistics
        unique_urls = len(set(run_urls))
        total_urls = len(run_urls)
        duplicates_in_run = total_urls - unique_urls
        
        run_stats.append({
            'run': i,
            'filename': filename,
            'total_urls': total_urls,
            'unique_urls': unique_urls,
            'duplicates': duplicates_in_run,
            'search_terms': len(run_search_terms)
        })
        
        print(f"   Total URLs: {total_urls}")
        print(f"   Unique URLs: {unique_urls}")
        print(f"   Duplicates in run: {duplicates_in_run}")
        print(f"   Search terms: {len(run_search_terms)}")
        
        # Domain breakdown for this run
        domain_counts = Counter(run_domains)
        print(f"   Top domains: {dict(domain_counts.most_common(3))}")
    
    # Overall analysis
    print(f"\n📈 OVERALL ANALYSIS")
    print("=" * 60)
    print(f"Total URLs across all runs: {len(all_urls)}")
    print(f"Unique URLs across all runs: {len(set(all_urls))}")
    print(f"Total duplicates across runs: {len(all_urls) - len(set(all_urls))}")
    
    # Cross-run duplicate analysis
    url_counts = Counter(all_urls)
    cross_run_duplicates = {url: count for url, count in url_counts.items() if count > 1}
    
    print(f"\n🔄 CROSS-RUN DUPLICATES:")
    print(f"URLs appearing in multiple runs: {len(cross_run_duplicates)}")
    
    if cross_run_duplicates:
        print("Most frequent URLs across runs:")
        for url, count in sorted(cross_run_duplicates.items(), key=lambda x: x[1], reverse=True)[:5]:
            print(f"   {url} (appears {count} times)")
    
    # Domain analysis across all runs
    domain_counts = Counter(all_domains)
    print(f"\n🌐 TOP DOMAINS ACROSS ALL RUNS:")
    for domain, count in domain_counts.most_common(10):
        print(f"   {domain}: {count} results")
    
    # Event platform analysis
    eventbrite_urls = [url for url in all_urls if 'eventbrite' in url]
    meetup_urls = [url for url in all_urls if 'meetup' in url]
    luma_urls = [url for url in all_urls if 'lu.ma' in url]
    
    print(f"\n🎫 EVENT PLATFORM ANALYSIS:")
    print(f"   Eventbrite: {len(eventbrite_urls)} URLs")
    print(f"   Meetup: {len(meetup_urls)} URLs")
    print(f"   Lu.ma: {len(luma_urls)} URLs")
    print(f"   Total event platform URLs: {len(eventbrite_urls) + len(meetup_urls) + len(luma_urls)}")
    print(f"   Event platform percentage: {((len(eventbrite_urls) + len(meetup_urls) + len(luma_urls)) / len(all_urls) * 100):.1f}%")
    
    # Consistency analysis
    print(f"\n📊 RUN CONSISTENCY:")
    for stat in run_stats:
        print(f"   Run {stat['run']}: {stat['total_urls']} URLs, {stat['unique_urls']} unique, {stat['duplicates']} duplicates")
    
    return {
        'total_runs': len(result_files),
        'total_urls': len(all_urls),
        'unique_urls': len(set(all_urls)),
        'cross_run_duplicates': len(cross_run_duplicates),
        'event_platform_percentage': (len(eventbrite_urls) + len(meetup_urls) + len(luma_urls)) / len(all_urls) * 100
    }

if __name__ == "__main__":
    analyze_multiple_runs() 