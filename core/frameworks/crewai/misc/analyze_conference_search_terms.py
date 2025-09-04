#!/usr/bin/env python3
"""
Analyze which search terms yielded the most conference events
"""

import sqlite3
from collections import defaultdict

def analyze_conference_search_terms():
    """Analyze search terms that produced the most conference events"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔍 ANALYZING CONFERENCE SEARCH TERMS")
    print("="*60)
    
    # Get all search terms with their conference counts
    cursor.execute("""
        SELECT search_term, 
               COUNT(*) as total_events,
               SUM(CASE WHEN event_type = 'conference' THEN 1 ELSE 0 END) as conference_events,
               SUM(CASE WHEN event_type = 'networking' THEN 1 ELSE 0 END) as networking_events,
               SUM(CASE WHEN event_type = 'pitch' THEN 1 ELSE 0 END) as pitch_events,
               SUM(CASE WHEN filter_category = 'keeper' THEN 1 ELSE 0 END) as keeper_events
        FROM events_500 
        GROUP BY search_term
        ORDER BY conference_events DESC, total_events DESC
    """)
    
    search_terms = cursor.fetchall()
    
    print(f"Found {len(search_terms)} unique search terms")
    
    # Show search terms with highest conference counts
    print(f"\n📊 SEARCH TERMS BY CONFERENCE EVENTS (Top 20):")
    print(f"{'Search Term':<40} {'Total':<6} {'Conf':<6} {'Net':<6} {'Pitch':<6} {'Keepers':<8} {'Conf %':<8}")
    print("-" * 90)
    
    for search_term, total, conf, net, pitch, keepers in search_terms[:20]:
        conf_pct = (conf / total * 100) if total > 0 else 0
        print(f"{search_term:<40} {total:<6} {conf:<6} {net:<6} {pitch:<6} {keepers:<8} {conf_pct:>6.1f}%")
    
    # Show search terms with highest conference percentage
    print(f"\n📊 SEARCH TERMS BY CONFERENCE PERCENTAGE (Top 20):")
    print(f"{'Search Term':<40} {'Total':<6} {'Conf':<6} {'Net':<6} {'Pitch':<6} {'Keepers':<8} {'Conf %':<8}")
    print("-" * 90)
    
    # Calculate conference percentage and sort
    search_terms_with_pct = []
    for search_term, total, conf, net, pitch, keepers in search_terms:
        conf_pct = (conf / total * 100) if total > 0 else 0
        search_terms_with_pct.append((search_term, total, conf, net, pitch, keepers, conf_pct))
    
    # Sort by conference percentage (descending)
    search_terms_with_pct.sort(key=lambda x: x[6], reverse=True)
    
    for search_term, total, conf, net, pitch, keepers, conf_pct in search_terms_with_pct[:20]:
        print(f"{search_term:<40} {total:<6} {conf:<6} {net:<6} {pitch:<6} {keepers:<8} {conf_pct:>6.1f}%")
    
    # Show search terms with zero conference events
    print(f"\n❌ SEARCH TERMS WITH ZERO CONFERENCE EVENTS:")
    print(f"{'Search Term':<40} {'Total':<6} {'Net':<6} {'Pitch':<6} {'Keepers':<8}")
    print("-" * 80)
    
    no_conf_terms = [term for term in search_terms_with_pct if term[2] == 0 and term[1] > 0]
    for search_term, total, conf, net, pitch, keepers, conf_pct in no_conf_terms[:10]:
        print(f"{search_term:<40} {total:<6} {net:<6} {pitch:<6} {keepers:<8}")
    
    if len(no_conf_terms) > 10:
        print(f"  ... and {len(no_conf_terms) - 10} more")
    
    # Show sample conference events from best search terms
    print(f"\n🎫 SAMPLE CONFERENCE EVENTS FROM BEST SEARCH TERMS:")
    
    best_terms = [term[0] for term in search_terms_with_pct[:5] if term[2] > 0]
    
    for search_term in best_terms:
        cursor.execute("""
            SELECT id, title, url, domain, event_type, filter_category
            FROM events_500 
            WHERE search_term = ? AND event_type = 'conference'
            LIMIT 3
        """, (search_term,))
        
        conf_events = cursor.fetchall()
        if conf_events:
            print(f"\n  🔍 '{search_term}' (conference events):")
            for record_id, title, url, domain, event_type, filter_cat in conf_events:
                print(f"    ID {record_id}: {title[:60]}...")
                print(f"      Domain: {domain} | Category: {filter_cat}")
    
    # Summary statistics
    total_events = sum(term[1] for term in search_terms)
    total_conferences = sum(term[2] for term in search_terms)
    total_networking = sum(term[3] for term in search_terms)
    total_pitch = sum(term[4] for term in search_terms)
    total_keepers = sum(term[5] for term in search_terms)
    
    print(f"\n📈 SUMMARY STATISTICS:")
    print(f"  Total events: {total_events}")
    print(f"  Total conferences: {total_conferences} ({total_conferences/total_events*100:.1f}%)")
    print(f"  Total networking: {total_networking} ({total_networking/total_events*100:.1f}%)")
    print(f"  Total pitch events: {total_pitch} ({total_pitch/total_events*100:.1f}%)")
    print(f"  Total keepers: {total_keepers} ({total_keepers/total_events*100:.1f}%)")
    
    # Recommendations
    print(f"\n🎯 RECOMMENDATIONS:")
    print(f"  • Best conference search terms: {', '.join([term[0] for term in search_terms_with_pct[:3] if term[2] > 0])}")
    print(f"  • Avoid for conferences: {', '.join([term[0] for term in no_conf_terms[:3]])}")
    
    conn.close()

if __name__ == "__main__":
    analyze_conference_search_terms() 