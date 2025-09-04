#!/usr/bin/env python3
"""
View the 500 results table
"""

import sqlite3

def view_table():
    """View the 500 results table"""
    
    conn = sqlite3.connect('events_500.db')
    cursor = conn.cursor()
    
    # Show table structure
    cursor.execute("PRAGMA table_info(events_500)")
    columns = cursor.fetchall()
    
    print("📋 TABLE STRUCTURE:")
    print("="*50)
    for col in columns:
        print(f"  {col[1]} ({col[2]})")
    
    # Show count
    cursor.execute("SELECT COUNT(*) FROM events_500")
    count = cursor.fetchone()[0]
    print(f"\n📊 TOTAL RECORDS: {count}")
    
    # Show sample data
    print(f"\n📋 SAMPLE DATA (first 5 rows):")
    print("="*80)
    cursor.execute("SELECT * FROM events_500 LIMIT 5")
    for row in cursor.fetchall():
        print(f"ID: {row[0]}")
        print(f"Title: {row[2][:60]}...")
        print(f"URL: {row[1][:60]}...")
        print(f"Search Term: {row[4]}")
        print(f"Domain: {row[7]}")
        print("---")
    
    # Show search terms
    print(f"\n🔍 SEARCH TERMS:")
    print("="*50)
    cursor.execute("SELECT DISTINCT search_term FROM events_500")
    for row in cursor.fetchall():
        print(f"  {row[0]}")
    
    conn.close()

if __name__ == "__main__":
    view_table() 