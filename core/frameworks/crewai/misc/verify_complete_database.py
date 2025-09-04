#!/usr/bin/env python3
"""
Verify the complete database with both filtered and raw results
"""

import sqlite3

def verify_complete_database():
    """Verify the complete database structure and data"""
    
    conn = sqlite3.connect('events_analysis.db')
    cursor = conn.cursor()
    
    # Show all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    
    print("📋 DATABASE TABLES:")
    print("="*50)
    for table in tables:
        print(f"  {table[0]}")
    
    # Events table stats
    cursor.execute("SELECT COUNT(*) FROM events")
    filtered_events = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT url) FROM events")
    unique_filtered_urls = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM events WHERE date_extracted IS NOT NULL")
    events_with_dates = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM events WHERE is_july_22_forward = 1")
    july_22_events = cursor.fetchone()[0]
    
    # Raw results table stats
    cursor.execute("SELECT COUNT(*) FROM raw_results")
    total_raw = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM raw_results WHERE is_filtered = 0")
    kept_raw = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM raw_results WHERE is_filtered = 1")
    filtered_raw = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT search_term) FROM raw_results")
    unique_search_terms = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT domain) FROM raw_results")
    unique_domains = cursor.fetchone()[0]
    
    print(f"\n📊 DATABASE SUMMARY:")
    print("="*50)
    print(f"Filtered Events Table:")
    print(f"  - Total events: {filtered_events}")
    print(f"  - Unique URLs: {unique_filtered_urls}")
    print(f"  - Events with dates: {events_with_dates}")
    print(f"  - July 22+ events: {july_22_events}")
    
    print(f"\nRaw Results Table:")
    print(f"  - Total raw results: {total_raw}")
    print(f"  - Results kept: {kept_raw} ({kept_raw/total_raw*100:.1f}%)")
    print(f"  - Results filtered: {filtered_raw} ({filtered_raw/total_raw*100:.1f}%)")
    print(f"  - Unique search terms: {unique_search_terms}")
    print(f"  - Unique domains: {unique_domains}")
    
    # Show sample data from both tables
    print(f"\n📋 SAMPLE FILTERED EVENTS (first 3):")
    print("="*50)
    cursor.execute("SELECT title, domain, search_term, date_extracted FROM events LIMIT 3")
    for row in cursor.fetchall():
        title, domain, search_term, date = row
        print(f"  Title: {title[:60]}...")
        print(f"  Domain: {domain}")
        print(f"  Search Term: {search_term}")
        print(f"  Date: {date or 'None'}")
        print("  ---")
    
    print(f"\n📋 SAMPLE RAW RESULTS (first 3):")
    print("="*50)
    cursor.execute("SELECT title, domain, search_term, is_filtered, filter_reason FROM raw_results LIMIT 3")
    for row in cursor.fetchall():
        title, domain, search_term, is_filtered, reason = row
        print(f"  Title: {title[:60]}...")
        print(f"  Domain: {domain}")
        print(f"  Search Term: {search_term}")
        print(f"  Filtered: {is_filtered}")
        print(f"  Reason: {reason}")
        print("  ---")
    
    # Show search term comparison
    print(f"\n🔍 SEARCH TERM COMPARISON (Top 5):")
    print("="*50)
    cursor.execute('''
        SELECT search_term, 
               COUNT(*) as raw_count,
               SUM(CASE WHEN is_filtered = 0 THEN 1 ELSE 0 END) as kept_count
        FROM raw_results 
        GROUP BY search_term 
        ORDER BY kept_count DESC 
        LIMIT 5
    ''')
    for term, raw_count, kept_count in cursor.fetchall():
        keep_pct = kept_count/raw_count*100 if raw_count > 0 else 0
        print(f"  {term}: {kept_count}/{raw_count} kept ({keep_pct:.1f}%)")
    
    conn.close()
    
    print(f"\n✅ DATABASE VERIFICATION COMPLETE!")
    print("You now have both filtered events and raw results for complete analysis!")

if __name__ == "__main__":
    verify_complete_database() 