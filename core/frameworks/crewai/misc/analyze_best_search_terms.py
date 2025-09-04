#!/usr/bin/env python3
"""
Analyze which search terms had the best performance
Rank by unique events found and overall efficiency
"""

import sqlite3
from collections import defaultdict

def analyze_best_search_terms():
    """Analyze which search terms had the best performance"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔍 ANALYZING BEST PERFORMING SEARCH TERMS")
    print("="*60)
    
    # 1. Rank search terms by unique events found
    print("\n🏆 TOP SEARCH TERMS BY UNIQUE EVENTS FOUND:")
    print("="*55)
    
    cursor.execute("""
        SELECT search_term,
               COUNT(*) as total_events,
               COUNT(DISTINCT duplicate_group_id) as unique_events,
               COUNT(*) - COUNT(DISTINCT duplicate_group_id) as duplicates,
               ROUND(COUNT(DISTINCT duplicate_group_id) * 100.0 / COUNT(*), 1) as unique_percentage,
               ROUND(COUNT(DISTINCT duplicate_group_id) * 100.0 / 20, 1) as efficiency_score
        FROM events_500 
        WHERE filter_category = 'keeper'
        GROUP BY search_term
        ORDER BY unique_events DESC, unique_percentage DESC
    """)
    
    search_terms = cursor.fetchall()
    
    print(f"{'Search Term':<40} {'Total':<6} {'Unique':<8} {'Dups':<6} {'Unique %':<10} {'Efficiency':<12}")
    print("-" * 90)
    
    for search_term, total, unique, dups, unique_pct, efficiency in search_terms:
        print(f"{search_term:<40} {total:<6} {unique:<8} {dups:<6} {unique_pct:>8.1f}% {efficiency:>10.1f}%")
    
    # 2. Best search terms by efficiency (unique events per search result)
    print(f"\n🎯 TOP SEARCH TERMS BY EFFICIENCY (Unique Events per Search):")
    print("="*65)
    
    cursor.execute("""
        SELECT search_term,
               COUNT(*) as total_events,
               COUNT(DISTINCT duplicate_group_id) as unique_events,
               ROUND(COUNT(DISTINCT duplicate_group_id) * 100.0 / COUNT(*), 1) as unique_percentage,
               ROUND(COUNT(DISTINCT duplicate_group_id) * 100.0 / 20, 1) as efficiency_score
        FROM events_500 
        WHERE filter_category = 'keeper'
        GROUP BY search_term
        HAVING unique_events >= 3
        ORDER BY efficiency_score DESC, unique_events DESC
    """)
    
    efficient_terms = cursor.fetchall()
    
    print(f"{'Search Term':<40} {'Total':<6} {'Unique':<8} {'Unique %':<10} {'Efficiency':<12}")
    print("-" * 85)
    
    for search_term, total, unique, unique_pct, efficiency in efficient_terms:
        print(f"{search_term:<40} {total:<6} {unique:<8} {unique_pct:>8.1f}% {efficiency:>10.1f}%")
    
    # 3. Search terms with 100% unique events (no internal duplication)
    print(f"\n✅ SEARCH TERMS WITH 100% UNIQUE EVENTS (No Internal Duplication):")
    print("="*65)
    
    cursor.execute("""
        SELECT search_term,
               COUNT(*) as total_events,
               COUNT(DISTINCT duplicate_group_id) as unique_events
        FROM events_500 
        WHERE filter_category = 'keeper'
        GROUP BY search_term
        HAVING COUNT(*) = COUNT(DISTINCT duplicate_group_id) AND COUNT(*) > 0
        ORDER BY unique_events DESC
    """)
    
    perfect_terms = cursor.fetchall()
    
    print(f"{'Search Term':<40} {'Total':<6} {'Unique':<8}")
    print("-" * 60)
    
    for search_term, total, unique in perfect_terms:
        print(f"{search_term:<40} {total:<6} {unique:<8}")
    
    # 4. Worst performing search terms (high duplication)
    print(f"\n❌ WORST PERFORMING SEARCH TERMS (High Duplication):")
    print("="*55)
    
    cursor.execute("""
        SELECT search_term,
               COUNT(*) as total_events,
               COUNT(DISTINCT duplicate_group_id) as unique_events,
               COUNT(*) - COUNT(DISTINCT duplicate_group_id) as duplicates,
               ROUND(COUNT(DISTINCT duplicate_group_id) * 100.0 / COUNT(*), 1) as unique_percentage
        FROM events_500 
        WHERE filter_category = 'keeper'
        GROUP BY search_term
        HAVING unique_percentage < 50 AND COUNT(*) > 1
        ORDER BY unique_percentage ASC, duplicates DESC
    """)
    
    worst_terms = cursor.fetchall()
    
    print(f"{'Search Term':<40} {'Total':<6} {'Unique':<8} {'Dups':<6} {'Unique %':<10}")
    print("-" * 80)
    
    for search_term, total, unique, dups, unique_pct in worst_terms:
        print(f"{search_term:<40} {total:<6} {unique:<8} {dups:<6} {unique_pct:>8.1f}%")
    
    # 5. Summary recommendations
    print(f"\n🎯 RECOMMENDATIONS FOR WEEKLY SYSTEM:")
    print("="*45)
    
    # Get top 10 most efficient terms
    cursor.execute("""
        SELECT search_term, COUNT(DISTINCT duplicate_group_id) as unique_events
        FROM events_500 
        WHERE filter_category = 'keeper'
        GROUP BY search_term
        ORDER BY unique_events DESC
        LIMIT 10
    """)
    
    top_terms = cursor.fetchall()
    
    print("  TOP 10 SEARCH TERMS FOR WEEKLY SYSTEM:")
    for i, (search_term, unique_events) in enumerate(top_terms, 1):
        print(f"    {i:2d}. {search_term} ({unique_events} unique events)")
    
    # Get terms to avoid
    cursor.execute("""
        SELECT search_term, COUNT(DISTINCT duplicate_group_id) as unique_events
        FROM events_500 
        WHERE filter_category = 'keeper'
        GROUP BY search_term
        HAVING unique_events = 0
        ORDER BY COUNT(*) DESC
    """)
    
    avoid_terms = cursor.fetchall()
    
    if avoid_terms:
        print(f"\n  SEARCH TERMS TO AVOID (0 unique events):")
        for search_term, unique_events in avoid_terms:
            print(f"    • {search_term}")
    
    conn.close()

if __name__ == "__main__":
    analyze_best_search_terms() 