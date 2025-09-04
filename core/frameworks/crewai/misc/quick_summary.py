import json

def analyze_chunks():
    """Analyze the first 2 chunks to see what we've learned."""
    
    # Load both chunks
    with open('crew_core/chunk_analysis_progress_1.json', 'r') as f:
        chunk1 = json.load(f)
    
    with open('crew_core/chunk_analysis_progress_2.json', 'r') as f:
        chunk2 = json.load(f)
    
    # Combine all events
    all_events = chunk1 + chunk2
    total_events = len(all_events)
    
    # Calculate statistics
    events_with_dates = sum(1 for e in all_events if e.get('has_date') == 'yes')
    future_events = sum(1 for e in all_events if e.get('future_event') == 'yes')
    
    score_1_3 = sum(1 for e in all_events if 1 <= e.get('score', 0) <= 3)
    score_4_6 = sum(1 for e in all_events if 4 <= e.get('score', 0) <= 6)
    score_7_10 = sum(1 for e in all_events if 7 <= e.get('score', 0) <= 10)
    
    rich_data = sum(1 for e in all_events if e.get('data_quality') == 'rich')
    medium_data = sum(1 for e in all_events if e.get('data_quality') == 'medium')
    poor_data = sum(1 for e in all_events if e.get('data_quality') == 'poor')
    
    # Find high-value events (score 7-10 with dates)
    high_value_events = [e for e in all_events if e.get('score', 0) >= 7 and e.get('has_date') == 'yes']
    
    # Find events that need scraping (poor data quality)
    need_scraping = [e for e in all_events if e.get('data_quality') == 'poor']
    
    print("=== QUICK SUMMARY OF FIRST 50 EVENTS ===")
    print(f"Total events analyzed: {total_events}")
    print(f"Events with dates: {events_with_dates} ({events_with_dates/total_events*100:.1f}%)")
    print(f"Future events: {future_events} ({future_events/total_events*100:.1f}%)")
    print()
    print("Score Distribution:")
    print(f"  Score 1-3: {score_1_3} ({score_1_3/total_events*100:.1f}%)")
    print(f"  Score 4-6: {score_4_6} ({score_4_6/total_events*100:.1f}%)")
    print(f"  Score 7-10: {score_7_10} ({score_7_10/total_events*100:.1f}%)")
    print()
    print("Data Quality Distribution:")
    print(f"  Rich data: {rich_data} ({rich_data/total_events*100:.1f}%)")
    print(f"  Medium data: {medium_data} ({medium_data/total_events*100:.1f}%)")
    print(f"  Poor data: {poor_data} ({poor_data/total_events*100:.1f}%)")
    print()
    print(f"High-value events (score 7-10 with dates): {len(high_value_events)}")
    print(f"Events needing scraping (poor data): {len(need_scraping)}")
    print()
    
    if high_value_events:
        print("=== HIGH-VALUE EVENTS FOUND ===")
        for i, event in enumerate(high_value_events[:5], 1):
            original = event.get('original_event', {})
            print(f"{i}. {original.get('title', 'N/A')}")
            print(f"   Score: {event.get('score')}")
            print(f"   Date: {original.get('date', 'N/A')}")
            print(f"   URL: {original.get('url', 'N/A')}")
            print(f"   Data quality: {event.get('data_quality')}")
            print()
    
    if need_scraping:
        print("=== EVENTS NEEDING SCRAPING ===")
        domains_needing_scraping = {}
        for event in need_scraping:
            domain = event.get('original_event', {}).get('domain', 'unknown')
            domains_needing_scraping[domain] = domains_needing_scraping.get(domain, 0) + 1
        
        print("Domains with poor data quality:")
        for domain, count in sorted(domains_needing_scraping.items(), key=lambda x: x[1], reverse=True):
            print(f"  {domain}: {count} events")

if __name__ == "__main__":
    analyze_chunks() 