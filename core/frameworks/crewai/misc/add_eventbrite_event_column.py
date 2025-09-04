#!/usr/bin/env python3
"""
Add eventbrite_event column to events_500 database
Marks actual Eventbrite events (with /e/ in URL) vs other Eventbrite pages
"""

import sqlite3
import re

def add_eventbrite_event_column():
    """Add eventbrite_event column to events_500 table"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔍 ADDING EVENTBRITE EVENT COLUMN")
    print("="*60)
    
    # Add eventbrite_event column if it doesn't exist
    try:
        cursor.execute("""
            ALTER TABLE events_500 
            ADD COLUMN eventbrite_event INTEGER DEFAULT 0
        """)
        print("✅ Added eventbrite_event column")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("ℹ️  eventbrite_event column already exists")
        else:
            raise e
    
    conn.commit()
    
    # Get all Eventbrite events
    cursor.execute("""
        SELECT id, url, title, domain, filter_category
        FROM events_500 
        WHERE domain LIKE '%eventbrite%'
        ORDER BY id
    """)
    
    eventbrite_events = cursor.fetchall()
    print(f"Found {len(eventbrite_events)} Eventbrite events")
    
    # Categorize Eventbrite URLs
    actual_events = []
    other_pages = []
    
    for record_id, url, title, domain, filter_category in eventbrite_events:
        # Check if URL contains /e/ (actual event)
        if '/e/' in url:
            actual_events.append(record_id)
            cursor.execute("""
                UPDATE events_500 
                SET eventbrite_event = 1 
                WHERE id = ?
            """, (record_id,))
        else:
            other_pages.append(record_id)
            cursor.execute("""
                UPDATE events_500 
                SET eventbrite_event = 0 
                WHERE id = ?
            """, (record_id,))
    
    # Mark all non-Eventbrite events as 0
    cursor.execute("""
        UPDATE events_500 
        SET eventbrite_event = 0 
        WHERE domain NOT LIKE '%eventbrite%'
    """)
    
    non_eventbrite_count = cursor.rowcount
    
    conn.commit()
    
    print(f"\n📊 RESULTS:")
    print(f"  Actual Eventbrite events (/e/): {len(actual_events)} events")
    print(f"  Other Eventbrite pages (/b/, /o/, /d/, /c/, etc.): {len(other_pages)} events")
    print(f"  Non-Eventbrite events: {non_eventbrite_count} events")
    
    # Verify the results
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE eventbrite_event = 1")
    actual_verify = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE eventbrite_event = 0")
    other_verify = cursor.fetchone()[0]
    
    print(f"\n✅ VERIFICATION:")
    print(f"  Events marked as actual Eventbrite events (1): {actual_verify}")
    print(f"  Events marked as other pages (0): {other_verify}")
    print(f"  Total events: {actual_verify + other_verify}")
    
    # Show sample actual Eventbrite events
    print(f"\n🎫 SAMPLE ACTUAL EVENTBRITE EVENTS (/e/):")
    cursor.execute("""
        SELECT id, url, title, domain
        FROM events_500 
        WHERE eventbrite_event = 1
        LIMIT 10
    """)
    
    for record_id, url, title, domain in cursor.fetchall():
        print(f"  ID {record_id}: {domain}")
        print(f"    URL: {url}")
        print(f"    Title: {title[:60]}...")
        print()
    
    # Show sample other Eventbrite pages
    print(f"\n📄 SAMPLE OTHER EVENTBRITE PAGES (/b/, /o/, /d/, /c/, etc.):")
    cursor.execute("""
        SELECT id, url, title, domain
        FROM events_500 
        WHERE eventbrite_event = 0 AND domain LIKE '%eventbrite%'
        LIMIT 10
    """)
    
    for record_id, url, title, domain in cursor.fetchall():
        print(f"  ID {record_id}: {domain}")
        print(f"    URL: {url}")
        print(f"    Title: {title[:60]}...")
        print()
    
    # Analyze URL patterns
    print(f"\n🔍 URL PATTERN ANALYSIS:")
    cursor.execute("""
        SELECT url, COUNT(*) as count
        FROM events_500 
        WHERE domain LIKE '%eventbrite%'
        GROUP BY url
        ORDER BY count DESC
        LIMIT 5
    """)
    
    url_patterns = cursor.fetchall()
    for url, count in url_patterns:
        if '/e/' in url:
            pattern = "Actual Event"
        elif '/b/' in url:
            pattern = "Business Page"
        elif '/o/' in url:
            pattern = "Organizer Page"
        elif '/d/' in url:
            pattern = "Discover Page"
        elif '/c/' in url:
            pattern = "Category Page"
        else:
            pattern = "Other Page"
        
        print(f"  {pattern}: {url} ({count} occurrences)")
    
    conn.close()
    
    print(f"\n🎯 NEXT STEPS:")
    print(f"  • Use 'eventbrite_event = 1' to filter actual Eventbrite events")
    print(f"  • Use 'eventbrite_event = 0' to filter other Eventbrite pages")
    print(f"  • Column ready for GUI filtering")

def show_eventbrite_filtering_examples():
    """Show examples of how to filter Eventbrite events"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print(f"\n🔍 EVENTBRITE FILTERING EXAMPLES:")
    print("="*60)
    
    # Example 1: Get actual Eventbrite events
    cursor.execute("""
        SELECT COUNT(*) 
        FROM events_500 
        WHERE eventbrite_event = 1
    """)
    actual_events = cursor.fetchone()[0]
    print(f"1. Actual Eventbrite events: {actual_events} events")
    print("   SQL: WHERE eventbrite_event = 1")
    
    # Example 2: Get other Eventbrite pages
    cursor.execute("""
        SELECT COUNT(*) 
        FROM events_500 
        WHERE eventbrite_event = 0 AND domain LIKE '%eventbrite%'
    """)
    other_pages = cursor.fetchone()[0]
    print(f"2. Other Eventbrite pages: {other_pages} events")
    print("   SQL: WHERE eventbrite_event = 0 AND domain LIKE '%eventbrite%'")
    
    # Example 3: Get actual Eventbrite events that are keepers
    cursor.execute("""
        SELECT COUNT(*) 
        FROM events_500 
        WHERE eventbrite_event = 1 AND filter_category = 'keeper'
    """)
    keeper_events = cursor.fetchone()[0]
    print(f"3. Actual Eventbrite keeper events: {keeper_events} events")
    print("   SQL: WHERE eventbrite_event = 1 AND filter_category = 'keeper'")
    
    # Example 4: Get actual Eventbrite events with future dates
    cursor.execute("""
        SELECT COUNT(*) 
        FROM events_500 
        WHERE eventbrite_event = 1 AND has_future_date = 1
    """)
    future_events = cursor.fetchone()[0]
    print(f"4. Future actual Eventbrite events: {future_events} events")
    print("   SQL: WHERE eventbrite_event = 1 AND has_future_date = 1")
    
    # Example 5: Get actual Eventbrite events by event type
    cursor.execute("""
        SELECT event_type, COUNT(*) as count
        FROM events_500 
        WHERE eventbrite_event = 1
        GROUP BY event_type
        ORDER BY count DESC
    """)
    
    event_types = cursor.fetchall()
    print(f"\n5. Actual Eventbrite events by type:")
    for event_type, count in event_types:
        event_type_name = event_type if event_type else "None"
        print(f"   {event_type_name}: {count} events")
    
    conn.close()

def analyze_eventbrite_url_patterns():
    """Analyze different Eventbrite URL patterns"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print(f"\n🔍 EVENTBRITE URL PATTERN ANALYSIS:")
    print("="*60)
    
    # Get all Eventbrite URLs and categorize them
    cursor.execute("""
        SELECT url, COUNT(*) as count
        FROM events_500 
        WHERE domain LIKE '%eventbrite%'
        GROUP BY url
        ORDER BY count DESC
    """)
    
    urls = cursor.fetchall()
    
    pattern_counts = {
        '/e/': 0,  # Actual events
        '/b/': 0,  # Business pages
        '/o/': 0,  # Organizer pages
        '/d/': 0,  # Discover pages
        '/c/': 0,  # Category pages
        'other': 0
    }
    
    for url, count in urls:
        if '/e/' in url:
            pattern_counts['/e/'] += count
        elif '/b/' in url:
            pattern_counts['/b/'] += count
        elif '/o/' in url:
            pattern_counts['/o/'] += count
        elif '/d/' in url:
            pattern_counts['/d/'] += count
        elif '/c/' in url:
            pattern_counts['/c/'] += count
        else:
            pattern_counts['other'] += count
    
    print(f"URL Pattern Breakdown:")
    for pattern, count in pattern_counts.items():
        if count > 0:
            print(f"  {pattern}: {count} events")
    
    conn.close()

if __name__ == "__main__":
    add_eventbrite_event_column()
    show_eventbrite_filtering_examples()
    analyze_eventbrite_url_patterns() 