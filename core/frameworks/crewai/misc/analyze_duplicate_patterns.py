#!/usr/bin/env python3
"""
Analyze what yielded duplication generally and domain duplication specifically
"""

import sqlite3
from collections import defaultdict

def analyze_duplicate_patterns():
    """Analyze search terms that produced the most duplicates"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔍 ANALYZING DUPLICATE PATTERNS")
    print("="*60)
    
    # 1. General duplication analysis
    print("\n📊 GENERAL DUPLICATION ANALYSIS:")
    print("="*40)
    
    cursor.execute("""
        SELECT search_term, 
               COUNT(*) as total_events,
               SUM(CASE WHEN filter_category = 'duplicate' THEN 1 ELSE 0 END) as duplicate_events,
               SUM(CASE WHEN filter_category = 'keeper' THEN 1 ELSE 0 END) as keeper_events,
               SUM(CASE WHEN filter_category = 'platform' THEN 1 ELSE 0 END) as platform_events,
               SUM(CASE WHEN filter_category = 'invalid' THEN 1 ELSE 0 END) as invalid_events
        FROM events_500 
        GROUP BY search_term
        ORDER BY duplicate_events DESC, total_events DESC
    """)
    
    search_terms = cursor.fetchall()
    
    print(f"{'Search Term':<40} {'Total':<6} {'Dups':<6} {'Keepers':<8} {'Platform':<8} {'Invalid':<8} {'Dup %':<8}")
    print("-" * 90)
    
    for search_term, total, dups, keepers, platform, invalid in search_terms:
        dup_pct = (dups / total * 100) if total > 0 else 0
        print(f"{search_term:<40} {total:<6} {dups:<6} {keepers:<8} {platform:<8} {invalid:<8} {dup_pct:>6.1f}%")
    
    # 2. Domain duplication analysis
    print(f"\n📊 DOMAIN DUPLICATION ANALYSIS:")
    print("="*40)
    
    cursor.execute("""
        SELECT search_term, 
               COUNT(*) as total_events,
               COUNT(DISTINCT domain) as unique_domains,
               COUNT(*) - COUNT(DISTINCT domain) as domain_duplicates,
               GROUP_CONCAT(DISTINCT domain) as domains
        FROM events_500 
        GROUP BY search_term
        HAVING domain_duplicates > 0
        ORDER BY domain_duplicates DESC, total_events DESC
    """)
    
    domain_dups = cursor.fetchall()
    
    print(f"{'Search Term':<40} {'Total':<6} {'Unique':<6} {'Dup':<6} {'Dup %':<8}")
    print("-" * 70)
    
    for search_term, total, unique_domains, domain_dups_count, domains in domain_dups:
        dup_pct = (domain_dups_count / total * 100) if total > 0 else 0
        print(f"{search_term:<40} {total:<6} {unique_domains:<6} {domain_dups_count:<6} {dup_pct:>6.1f}%")
    
    # 3. Show domains with most duplication
    print(f"\n📊 DOMAINS WITH MOST DUPLICATION:")
    print("="*40)
    
    cursor.execute("""
        SELECT domain, 
               COUNT(*) as total_events,
               COUNT(DISTINCT search_term) as search_terms,
               GROUP_CONCAT(DISTINCT search_term) as search_terms_list
        FROM events_500 
        GROUP BY domain
        HAVING total_events > 1
        ORDER BY total_events DESC
        LIMIT 15
    """)
    
    domain_analysis = cursor.fetchall()
    
    print(f"{'Domain':<30} {'Events':<8} {'Search Terms':<12}")
    print("-" * 50)
    
    for domain, total, search_terms_count, search_terms_list in domain_analysis:
        print(f"{domain:<30} {total:<8} {search_terms_count:<12}")
    
    # Summary statistics
    total_events = sum(term[1] for term in search_terms)
    total_duplicates = sum(term[2] for term in search_terms)
    total_domain_dups = sum(term[3] for term in domain_dups)
    
    print(f"\n📈 SUMMARY STATISTICS:")
    print(f"  Total events: {total_events}")
    print(f"  Total duplicates: {total_duplicates} ({total_duplicates/total_events*100:.1f}%)")
    print(f"  Total domain duplicates: {total_domain_dups}")
    
    conn.close()

if __name__ == "__main__":
    analyze_duplicate_patterns() 