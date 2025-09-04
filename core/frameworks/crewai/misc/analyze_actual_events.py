#!/usr/bin/env python3
"""
Analyze what actually yielded real events vs platform pages vs index sites
Count how many actual events we got from all of this
"""

import sqlite3
from collections import defaultdict

def analyze_actual_events():
    """Analyze what actually yielded real events vs platform pages vs index sites"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔍 ANALYZING ACTUAL EVENTS VS PLATFORM/INDEX SITES")
    print("="*70)
    
    # 1. Overall breakdown by filter_category
    print("\n📊 OVERALL BREAKDOWN BY CATEGORY:")
    print("="*40)
    
    cursor.execute("""
        SELECT filter_category, 
               COUNT(*) as count,
               ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM events_500), 1) as percentage
        FROM events_500 
        GROUP BY filter_category
        ORDER BY count DESC
    """)
    
    categories = cursor.fetchall()
    
    print(f"{'Category':<15} {'Count':<8} {'Percentage':<12}")
    print("-" * 35)
    
    for category, count, percentage in categories:
        print(f"{category:<15} {count:<8} {percentage:<12}%")
    
    # 2. Search terms that yielded actual events (keepers)
    print(f"\n📊 SEARCH TERMS THAT YIELDED ACTUAL EVENTS (Keepers):")
    print("="*60)
    
    cursor.execute("""
        SELECT search_term, 
               COUNT(*) as total_events,
               SUM(CASE WHEN filter_category = 'keeper' THEN 1 ELSE 0 END) as actual_events,
               SUM(CASE WHEN filter_category = 'platform' THEN 1 ELSE 0 END) as platform_pages,
               SUM(CASE WHEN filter_category = 'invalid' THEN 1 ELSE 0 END) as invalid_pages,
               ROUND(SUM(CASE WHEN filter_category = 'keeper' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) as event_percentage
        FROM events_500 
        GROUP BY search_term
        HAVING actual_events > 0
        ORDER BY actual_events DESC, event_percentage DESC
    """)
    
    event_terms = cursor.fetchall()
    
    print(f"{'Search Term':<40} {'Total':<6} {'Events':<8} {'Platform':<8} {'Invalid':<8} {'Event %':<8}")
    print("-" * 90)
    
    for search_term, total, events, platform, invalid, event_pct in event_terms:
        print(f"{search_term:<40} {total:<6} {events:<8} {platform:<8} {invalid:<8} {event_pct:>6.1f}%")
    
    # 3. Search terms that yielded NO actual events
    print(f"\n❌ SEARCH TERMS THAT YIELDED NO ACTUAL EVENTS:")
    print("="*50)
    
    cursor.execute("""
        SELECT search_term, 
               COUNT(*) as total_events,
               SUM(CASE WHEN filter_category = 'platform' THEN 1 ELSE 0 END) as platform_pages,
               SUM(CASE WHEN filter_category = 'invalid' THEN 1 ELSE 0 END) as invalid_pages,
               SUM(CASE WHEN filter_category = 'duplicate' THEN 1 ELSE 0 END) as duplicates
        FROM events_500 
        GROUP BY search_term
        HAVING SUM(CASE WHEN filter_category = 'keeper' THEN 1 ELSE 0 END) = 0
        ORDER BY total_events DESC
    """)
    
    no_event_terms = cursor.fetchall()
    
    print(f"{'Search Term':<40} {'Total':<6} {'Platform':<8} {'Invalid':<8} {'Duplicates':<10}")
    print("-" * 80)
    
    for search_term, total, platform, invalid, duplicates in no_event_terms:
        print(f"{search_term:<40} {total:<6} {platform:<8} {invalid:<8} {duplicates:<10}")
    
    # 4. Domains that yielded actual events
    print(f"\n🏆 DOMAINS THAT YIELDED ACTUAL EVENTS:")
    print("="*40)
    
    cursor.execute("""
        SELECT domain, 
               COUNT(*) as total_events,
               SUM(CASE WHEN filter_category = 'keeper' THEN 1 ELSE 0 END) as actual_events,
               ROUND(SUM(CASE WHEN filter_category = 'keeper' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) as event_percentage
        FROM events_500 
        GROUP BY domain
        HAVING actual_events > 0
        ORDER BY actual_events DESC, event_percentage DESC
        LIMIT 20
    """)
    
    event_domains = cursor.fetchall()
    
    print(f"{'Domain':<35} {'Total':<6} {'Events':<8} {'Event %':<8}")
    print("-" * 60)
    
    for domain, total, events, event_pct in event_domains:
        print(f"{domain:<35} {total:<6} {events:<8} {event_pct:>6.1f}%")
    
    # 5. Summary statistics
    print(f"\n📈 SUMMARY STATISTICS:")
    print("="*30)
    
    cursor.execute("""
        SELECT 
            COUNT(*) as total_results,
            SUM(CASE WHEN filter_category = 'keeper' THEN 1 ELSE 0 END) as actual_events,
            SUM(CASE WHEN filter_category = 'platform' THEN 1 ELSE 0 END) as platform_pages,
            SUM(CASE WHEN filter_category = 'invalid' THEN 1 ELSE 0 END) as invalid_pages,
            SUM(CASE WHEN filter_category = 'duplicate' THEN 1 ELSE 0 END) as duplicates
        FROM events_500
    """)
    
    summary = cursor.fetchone()
    total_results, actual_events, platform_pages, invalid_pages, duplicates = summary
    
    print(f"  Total search results: {total_results}")
    print(f"  Actual events found: {actual_events} ({actual_events/total_results*100:.1f}%)")
    print(f"  Platform pages: {platform_pages} ({platform_pages/total_results*100:.1f}%)")
    print(f"  Invalid pages: {invalid_pages} ({invalid_pages/total_results*100:.1f}%)")
    print(f"  Duplicates: {duplicates} ({duplicates/total_results*100:.1f}%)")
    
    # 6. Event quality breakdown
    print(f"\n🎯 EVENT QUALITY BREAKDOWN:")
    print("="*30)
    
    cursor.execute("""
        SELECT 
            event_type,
            COUNT(*) as count,
            ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM events_500 WHERE filter_category = 'keeper'), 1) as percentage
        FROM events_500 
        WHERE filter_category = 'keeper'
        GROUP BY event_type
        ORDER BY count DESC
    """)
    
    event_types = cursor.fetchall()
    
    print(f"{'Event Type':<15} {'Count':<8} {'Percentage':<12}")
    print("-" * 35)
    
    for event_type, count, percentage in event_types:
        event_type_str = event_type if event_type else "unknown"
        print(f"{event_type_str:<15} {count:<8} {percentage:<12}%")
    
    # 7. Future vs past events
    print(f"\n📅 FUTURE VS PAST EVENTS:")
    print("="*25)
    
    cursor.execute("""
        SELECT 
            SUM(CASE WHEN has_future_date = 1 THEN 1 ELSE 0 END) as future_events,
            SUM(CASE WHEN has_future_date = 0 AND event_date IS NOT NULL THEN 1 ELSE 0 END) as past_events,
            SUM(CASE WHEN event_date IS NULL THEN 1 ELSE 0 END) as no_date_events
        FROM events_500 
        WHERE filter_category = 'keeper'
    """)
    
    date_breakdown = cursor.fetchone()
    future_events, past_events, no_date_events = date_breakdown
    
    print(f"  Future events: {future_events}")
    print(f"  Past events: {past_events}")
    print(f"  No date events: {no_date_events}")
    print(f"  Total events: {actual_events}")
    
    conn.close()

if __name__ == "__main__":
    analyze_actual_events() 