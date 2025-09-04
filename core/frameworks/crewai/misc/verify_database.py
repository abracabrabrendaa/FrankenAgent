#!/usr/bin/env python3
"""
Quick verification of the events database
"""

import sqlite3

def verify_database():
    """Verify the database structure and show sample data"""
    
    conn = sqlite3.connect('events_analysis.db')
    cursor = conn.cursor()
    
    # Show table schema
    cursor.execute("PRAGMA table_info(events)")
    columns = cursor.fetchall()
    
    print("📋 DATABASE SCHEMA:")
    print("="*50)
    for col in columns:
        print(f"  {col[1]} ({col[2]})")
    
    # Show sample data
    cursor.execute("SELECT * FROM events LIMIT 3")
    sample_data = cursor.fetchall()
    
    print(f"\n📊 SAMPLE DATA (first 3 rows):")
    print("="*50)
    for row in sample_data:
        print(f"  ID: {row[0]}")
        print(f"  URL: {row[1][:80]}...")
        print(f"  Title: {row[2][:60]}...")
        print(f"  Domain: {row[3]}")
        print(f"  Search Term: {row[4]}")
        print(f"  Has Date: {row[6] is not None}")
        print(f"  Is Future: {row[7]}")
        print(f"  Is July 22+: {row[8]}")
        print("  ---")
    
    # Show some quick stats
    cursor.execute("SELECT COUNT(*) FROM events")
    total = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT url) FROM events")
    unique = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM events WHERE date_extracted IS NOT NULL")
    with_dates = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM events WHERE is_july_22_forward = 1")
    july_22 = cursor.fetchone()[0]
    
    print(f"\n✅ VERIFICATION COMPLETE:")
    print(f"   Total events: {total}")
    print(f"   Unique URLs: {unique}")
    print(f"   Events with dates: {with_dates}")
    print(f"   July 22+ events: {july_22}")
    
    conn.close()

if __name__ == "__main__":
    verify_database() 