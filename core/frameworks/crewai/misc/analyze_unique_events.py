#!/usr/bin/env python3
"""
Analyze how many unique events we actually found vs duplicates
Show the true event discovery count
"""

import sqlite3
from collections import defaultdict

def analyze_unique_events():
    """Analyze unique events vs duplicates to show true event discovery count"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔍 ANALYZING UNIQUE EVENTS VS DUPLICATES")
    print("="*60)
    
    # 1. Count unique events by duplicate_group_id
    print("\n📊 UNIQUE EVENTS ANALYSIS:")
    print("="*40)
    
    cursor.execute("""
        SELECT 
            COUNT(*) as total_events,
            COUNT(DISTINCT duplicate_group_id) as unique_events,
            COUNT(*) - COUNT(DISTINCT duplicate_group_id) as duplicate_events,
            ROUND(COUNT(DISTINCT duplicate_group_id) * 100.0 / COUNT(*), 1) as unique_percentage
        FROM events_500 
        WHERE filter_category = 'keeper'
    """)
    
    unique_stats = cursor.fetchone()
    total_events, unique_events, duplicate_events, unique_percentage = unique_stats
    
    print(f"  Total keeper events: {total_events}")
    print(f"  Unique events: {unique_events}")
    print(f"  Duplicate events: {duplicate_events}")
    print(f"  Unique percentage: {unique_percentage}%")
    
    # 2. Show duplicate groups with most events
    print(f"\n📊 DUPLICATE GROUPS WITH MOST EVENTS:")
    print("="*50)
    
    cursor.execute("""
        SELECT duplicate_group_id, 
               COUNT(*) as event_count,
               GROUP_CONCAT(DISTINCT search_term) as search_terms,
               GROUP_CONCAT(DISTINCT domain) as domains
        FROM events_500 
        WHERE filter_category = 'keeper' AND duplicate_group_id IS NOT NULL
        GROUP BY duplicate_group_id
        HAVING COUNT(*) > 1
        ORDER BY event_count DESC
        LIMIT 15
    """)
    
    duplicate_groups = cursor.fetchall()
    
    print(f"{'Group ID':<10} {'Count':<8} {'Search Terms':<30} {'Domains':<20}")
    print("-" * 70)
    
    for group_id, count, search_terms, domains in duplicate_groups:
        search_terms_short = search_terms[:28] + "..." if len(search_terms) > 30 else search_terms
        domains_short = domains[:18] + "..." if len(domains) > 20 else domains
        print(f"{group_id:<10} {count:<8} {search_terms_short:<30} {domains_short:<20}")
    
    # 3. Show search terms that found the most unique events
    print(f"\n📊 SEARCH TERMS BY UNIQUE EVENTS FOUND:")
    print("="*50)
    
    cursor.execute("""
        SELECT search_term,
               COUNT(*) as total_events,
               COUNT(DISTINCT duplicate_group_id) as unique_events,
               COUNT(*) - COUNT(DISTINCT duplicate_group_id) as duplicates,
               ROUND(COUNT(DISTINCT duplicate_group_id) * 100.0 / COUNT(*), 1) as unique_percentage
        FROM events_500 
        WHERE filter_category = 'keeper'
        GROUP BY search_term
        ORDER BY unique_events DESC, unique_percentage DESC
    """)
    
    search_term_unique = cursor.fetchall()
    
    print(f"{'Search Term':<40} {'Total':<6} {'Unique':<8} {'Dups':<6} {'Unique %':<10}")
    print("-" * 80)
    
    for search_term, total, unique, dups, unique_pct in search_term_unique:
        print(f"{search_term:<40} {total:<6} {unique:<8} {dups:<6} {unique_pct:>8.1f}%")
    
    # 4. Show domains that yielded the most unique events
    print(f"\n📊 DOMAINS BY UNIQUE EVENTS FOUND:")
    print("="*40)
    
    cursor.execute("""
        SELECT domain,
               COUNT(*) as total_events,
               COUNT(DISTINCT duplicate_group_id) as unique_events,
               COUNT(*) - COUNT(DISTINCT duplicate_group_id) as duplicates,
               ROUND(COUNT(DISTINCT duplicate_group_id) * 100.0 / COUNT(*), 1) as unique_percentage
        FROM events_500 
        WHERE filter_category = 'keeper'
        GROUP BY domain
        HAVING unique_events > 0
        ORDER BY unique_events DESC, unique_percentage DESC
        LIMIT 15
    """)
    
    domain_unique = cursor.fetchall()
    
    print(f"{'Domain':<35} {'Total':<6} {'Unique':<8} {'Dups':<6} {'Unique %':<10}")
    print("-" * 75)
    
    for domain, total, unique, dups, unique_pct in domain_unique:
        print(f"{domain:<35} {total:<6} {unique:<8} {dups:<6} {unique_pct:>8.1f}%")
    
    # 5. Overall statistics
    print(f"\n📈 OVERALL UNIQUE EVENT STATISTICS:")
    print("="*40)
    
    cursor.execute("""
        SELECT 
            COUNT(*) as total_search_results,
            SUM(CASE WHEN filter_category = 'keeper' THEN 1 ELSE 0 END) as total_events,
            COUNT(DISTINCT CASE WHEN filter_category = 'keeper' THEN duplicate_group_id END) as unique_events,
            SUM(CASE WHEN filter_category = 'duplicate' THEN 1 ELSE 0 END) as total_duplicates,
            SUM(CASE WHEN filter_category = 'platform' THEN 1 ELSE 0 END) as platform_pages,
            SUM(CASE WHEN filter_category = 'invalid' THEN 1 ELSE 0 END) as invalid_pages
        FROM events_500
    """)
    
    overall = cursor.fetchone()
    total_results, total_events, unique_events, total_dups, platform_pages, invalid_pages = overall
    
    print(f"  Total search results: {total_results}")
    print(f"  Total events found: {total_events} ({total_events/total_results*100:.1f}%)")
    print(f"  UNIQUE events found: {unique_events} ({unique_events/total_results*100:.1f}%)")
    print(f"  Event duplicates: {total_events - unique_events}")
    print(f"  Total duplicates (all types): {total_dups}")
    print(f"  Platform pages: {platform_pages}")
    print(f"  Invalid pages: {invalid_pages}")
    
    # 6. Event discovery efficiency
    print(f"\n🎯 EVENT DISCOVERY EFFICIENCY:")
    print("="*35)
    
    efficiency = (unique_events / total_results) * 100
    print(f"  Unique event discovery rate: {efficiency:.1f}%")
    print(f"  Duplication rate: {((total_events - unique_events) / total_events * 100):.1f}%")
    print(f"  Search efficiency: {unique_events} unique events from {total_results} searches")
    
    conn.close()

if __name__ == "__main__":
    analyze_unique_events() 