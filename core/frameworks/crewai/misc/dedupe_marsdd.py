#!/usr/bin/env python3
"""
Dedupe marsdd events specifically - leave only 1 unique
"""

import sqlite3
import re

def add_marsdd_deduped_column():
    """Add column to mark marsdd deduplication"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            ALTER TABLE events_500 
            ADD COLUMN marsdd_deduped BOOLEAN
        """)
        print("✅ Added marsdd_deduped column")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("ℹ️  Column marsdd_deduped already exists")
        else:
            raise e
    
    conn.commit()
    conn.close()

def dedupe_marsdd():
    """Dedupe marsdd events - keep only 1 unique"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔍 Finding marsdd events...")
    
    # Find all marsdd events
    cursor.execute("""
        SELECT id, url, title, snippet 
        FROM events_500 
        WHERE url LIKE '%marsdd%' OR title LIKE '%marsdd%' OR snippet LIKE '%marsdd%'
        ORDER BY id
    """)
    marsdd_events = cursor.fetchall()
    
    print(f"Found {len(marsdd_events)} marsdd events")
    
    if len(marsdd_events) == 0:
        print("No marsdd events found")
        return
    
    # Show all marsdd events
    print(f"\n🔍 ALL MARSDD EVENTS:")
    for record_id, url, title, snippet in marsdd_events:
        print(f"  ID {record_id}: {title[:60]}... | URL: {url[:50]}...")
    
    # Keep the first one (lowest ID) as the unique representative
    if marsdd_events:
        unique_id = marsdd_events[0][0]
        
        # Mark all marsdd events as deduped
        cursor.execute("""
            UPDATE events_500 
            SET marsdd_deduped = TRUE
            WHERE url LIKE '%marsdd%' OR title LIKE '%marsdd%' OR snippet LIKE '%marsdd%'
        """)
        
        # Mark the unique one as not deduped (so it's kept)
        cursor.execute("""
            UPDATE events_500 
            SET marsdd_deduped = FALSE
            WHERE id = ?
        """, (unique_id,))
        
        print(f"\n✅ Kept ID {unique_id} as unique marsdd representative")
        print(f"  Title: {marsdd_events[0][2]}")
    
    conn.commit()
    conn.close()

def show_marsdd_analysis():
    """Show marsdd deduplication analysis"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print(f"\n📊 MARSDD DEDUPLICATION ANALYSIS")
    print("="*50)
    
    # Count marsdd events
    cursor.execute("""
        SELECT COUNT(*) FROM events_500 
        WHERE url LIKE '%marsdd%' OR title LIKE '%marsdd%' OR snippet LIKE '%marsdd%'
    """)
    total_marsdd = cursor.fetchone()[0]
    
    cursor.execute("""
        SELECT COUNT(*) FROM events_500 
        WHERE (url LIKE '%marsdd%' OR title LIKE '%marsdd%' OR snippet LIKE '%marsdd%')
        AND marsdd_deduped = FALSE
    """)
    unique_marsdd = cursor.fetchone()[0]
    
    cursor.execute("""
        SELECT COUNT(*) FROM events_500 
        WHERE (url LIKE '%marsdd%' OR title LIKE '%marsdd%' OR snippet LIKE '%marsdd%')
        AND marsdd_deduped = TRUE
    """)
    deduped_marsdd = cursor.fetchone()[0]
    
    print(f"  Total marsdd events: {total_marsdd}")
    print(f"  Unique marsdd events: {unique_marsdd}")
    print(f"  Deduped marsdd events: {deduped_marsdd}")
    
    # Show the unique marsdd event
    cursor.execute("""
        SELECT id, title, url, event_type, is_after_july_22_2025, filter_category
        FROM events_500 
        WHERE (url LIKE '%marsdd%' OR title LIKE '%marsdd%' OR snippet LIKE '%marsdd%')
        AND marsdd_deduped = FALSE
    """)
    
    print(f"\n🔍 UNIQUE MARSDD EVENT:")
    for record_id, title, url, event_type, after_july_22, filter_cat in cursor.fetchall():
        future_mark = " 🚀" if after_july_22 else ""
        print(f"  ID {record_id}: {title}")
        print(f"    URL: {url}")
        print(f"    Type: {event_type} | Category: {filter_cat}{future_mark}")
    
    # Show sample deduped marsdd events
    cursor.execute("""
        SELECT id, title, url
        FROM events_500 
        WHERE (url LIKE '%marsdd%' OR title LIKE '%marsdd%' OR snippet LIKE '%marsdd%')
        AND marsdd_deduped = TRUE
        LIMIT 3
    """)
    
    print(f"\n🗑️  SAMPLE DEDUPED MARSDD EVENTS:")
    for record_id, title, url in cursor.fetchall():
        print(f"  ID {record_id}: {title[:60]}...")
        print(f"    URL: {url[:50]}...")
    
    conn.close()

if __name__ == "__main__":
    print("🚀 Starting marsdd deduplication...")
    
    # Step 1: Add column
    add_marsdd_deduped_column()
    
    # Step 2: Dedupe marsdd events
    dedupe_marsdd()
    
    # Step 3: Show analysis
    show_marsdd_analysis()
    
    print("\n✅ Marsdd deduplication complete!") 