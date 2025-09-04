#!/usr/bin/env python3
"""
Analyze which search terms yielded the most invalid events
"""

import sqlite3
from collections import defaultdict

def analyze_invalid_search_terms():
    """Analyze search terms that produced the most invalid events"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔍 ANALYZING INVALID SEARCH TERMS")
    print("="*60)
    
    # Get all search terms with their event counts and validity
    cursor.execute("""
        SELECT search_term, 
               COUNT(*) as total_events,
               SUM(CASE WHEN is_valid_event = 0 THEN 1 ELSE 0 END) as invalid_events,
               SUM(CASE WHEN is_valid_event = 1 THEN 1 ELSE 0 END) as valid_events,
               SUM(CASE WHEN filter_category = 'keeper' THEN 1 ELSE 0 END) as keeper_events
        FROM events_500 
        GROUP BY search_term
        ORDER BY invalid_events DESC, total_events DESC
    """)
    
    search_terms = cursor.fetchall()
    
    print(f"Found {len(search_terms)} unique search terms")
    
    # Show search terms with highest invalid counts
    print(f"\n📊 SEARCH TERMS BY INVALID EVENTS (Top 20):")
    print(f"{'Search Term':<40} {'Total':<6} {'Invalid':<8} {'Valid':<6} {'Keepers':<8} {'Invalid %':<10}")
    print("-" * 90)
    
    for search_term, total, invalid, valid, keepers in search_terms[:20]:
        invalid_pct = (invalid / total * 100) if total > 0 else 0
        print(f"{search_term:<40} {total:<6} {invalid:<8} {valid:<6} {keepers:<8} {invalid_pct:>6.1f}%")
    
    # Show search terms with highest invalid percentage
    print(f"\n📊 SEARCH TERMS BY INVALID PERCENTAGE (Top 20):")
    print(f"{'Search Term':<40} {'Total':<6} {'Invalid':<8} {'Valid':<6} {'Keepers':<8} {'Invalid %':<10}")
    print("-" * 90)
    
    # Calculate invalid percentage and sort
    search_terms_with_pct = []
    for search_term, total, invalid, valid, keepers in search_terms:
        invalid_pct = (invalid / total * 100) if total > 0 else 0
        search_terms_with_pct.append((search_term, total, invalid, valid, keepers, invalid_pct))
    
    # Sort by invalid percentage (descending)
    search_terms_with_pct.sort(key=lambda x: x[5], reverse=True)
    
    for search_term, total, invalid, valid, keepers, invalid_pct in search_terms_with_pct[:20]:
        print(f"{search_term:<40} {total:<6} {invalid:<8} {valid:<6} {keepers:<8} {invalid_pct:>6.1f}%")
    
    # Show search terms with zero invalid events
    print(f"\n✅ SEARCH TERMS WITH ZERO INVALID EVENTS:")
    print(f"{'Search Term':<40} {'Total':<6} {'Valid':<6} {'Keepers':<8}")
    print("-" * 70)
    
    perfect_terms = [term for term in search_terms_with_pct if term[2] == 0 and term[1] > 0]
    for search_term, total, invalid, valid, keepers, invalid_pct in perfect_terms[:10]:
        print(f"{search_term:<40} {total:<6} {valid:<6} {keepers:<8}")
    
    if len(perfect_terms) > 10:
        print(f"  ... and {len(perfect_terms) - 10} more")
    
    # Show sample invalid events from worst search terms
    print(f"\n❌ SAMPLE INVALID EVENTS FROM WORST SEARCH TERMS:")
    
    worst_terms = [term[0] for term in search_terms_with_pct[:5] if term[2] > 0]
    
    for search_term in worst_terms:
        cursor.execute("""
            SELECT id, title, url, domain, is_valid_event, filter_category
            FROM events_500 
            WHERE search_term = ? AND is_valid_event = 0
            LIMIT 3
        """, (search_term,))
        
        invalid_events = cursor.fetchall()
        if invalid_events:
            print(f"\n  🔍 '{search_term}' (invalid events):")
            for record_id, title, url, domain, is_valid, filter_cat in invalid_events:
                print(f"    ID {record_id}: {title[:60]}...")
                print(f"      Domain: {domain} | Category: {filter_cat}")
    
    # Summary statistics
    total_events = sum(term[1] for term in search_terms)
    total_invalid = sum(term[2] for term in search_terms)
    total_valid = sum(term[3] for term in search_terms)
    total_keepers = sum(term[4] for term in search_terms)
    
    print(f"\n📈 SUMMARY STATISTICS:")
    print(f"  Total events: {total_events}")
    print(f"  Total invalid: {total_invalid} ({total_invalid/total_events*100:.1f}%)")
    print(f"  Total valid: {total_valid} ({total_valid/total_events*100:.1f}%)")
    print(f"  Total keepers: {total_keepers} ({total_keepers/total_events*100:.1f}%)")
    
    # Recommendations
    print(f"\n🎯 RECOMMENDATIONS:")
    print(f"  • Avoid search terms with >50% invalid rate")
    print(f"  • Focus on search terms with 0% invalid rate")
    print(f"  • Search terms to avoid: {', '.join([term[0] for term in search_terms_with_pct[:5] if term[5] > 50])}")
    
    conn.close()

if __name__ == "__main__":
    analyze_invalid_search_terms() 