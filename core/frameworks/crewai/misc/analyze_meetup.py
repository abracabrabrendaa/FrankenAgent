#!/usr/bin/env python3
"""
Analyze Meetup events to see what they actually are
"""

import sqlite3

def analyze_meetup_events():
    """Analyze all Meetup events in detail"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔍 ANALYZING MEETUP EVENTS")
    print("="*60)
    
    # Get all Meetup events with their details
    cursor.execute("""
        SELECT id, title, url, snippet, filter_category, 
               is_valid_event, is_platform_page, event_type,
               duplicate_group_id, marsdd_deduped
        FROM events_500 
        WHERE domain = 'meetup.com'
        ORDER BY id
    """)
    
    meetup_events = cursor.fetchall()
    
    print(f"Total Meetup events: {len(meetup_events)}")
    
    # Categorize by filter_category
    categories = {}
    for event in meetup_events:
        category = event[4]  # filter_category
        if category not in categories:
            categories[category] = []
        categories[category].append(event)
    
    print(f"\n📊 BREAKDOWN BY FILTER CATEGORY:")
    for category, events in categories.items():
        print(f"  {category}: {len(events)} events")
    
    # Show details for each category
    for category, events in categories.items():
        print(f"\n🔍 {category.upper()} EVENTS ({len(events)}):")
        print("-" * 50)
        
        for record_id, title, url, snippet, filter_cat, is_valid, is_platform, event_type, dup_group, marsdd_deduped in events:
            print(f"  ID {record_id}: {title}")
            print(f"    URL: {url}")
            print(f"    Valid: {is_valid} | Platform: {is_platform} | Type: {event_type}")
            print(f"    Dup Group: {dup_group} | MarsDD: {marsdd_deduped}")
            print(f"    Snippet: {snippet[:100]}...")
            print()
    
    # Show events by duplicate groups
    print(f"\n🔗 DUPLICATE GROUP ANALYSIS:")
    cursor.execute("""
        SELECT duplicate_group_id, COUNT(*) as count,
               GROUP_CONCAT(id) as ids,
               GROUP_CONCAT(title) as titles
        FROM events_500 
        WHERE domain = 'meetup.com' AND duplicate_group_id IS NOT NULL
        GROUP BY duplicate_group_id
        ORDER BY count DESC
    """)
    
    dup_groups = cursor.fetchall()
    
    print(f"Meetup events in duplicate groups: {len(dup_groups)} groups")
    
    for dup_group_id, count, ids, titles in dup_groups:
        print(f"\n  Group {dup_group_id} ({count} events):")
        print(f"    IDs: {ids}")
        print(f"    Titles: {titles[:100]}...")
    
    # Show events not in any duplicate group
    cursor.execute("""
        SELECT id, title, url, filter_category
        FROM events_500 
        WHERE domain = 'meetup.com' AND duplicate_group_id IS NULL
    """)
    
    standalone_events = cursor.fetchall()
    
    print(f"\n🔹 STANDALONE MEETUP EVENTS ({len(standalone_events)}):")
    for record_id, title, url, filter_cat in standalone_events:
        print(f"  ID {record_id}: {title}")
        print(f"    Category: {filter_cat}")
        print(f"    URL: {url}")
        print()
    
    # Show events by validity
    print(f"\n✅ VALIDITY ANALYSIS:")
    cursor.execute("""
        SELECT is_valid_event, COUNT(*) as count
        FROM events_500 
        WHERE domain = 'meetup.com'
        GROUP BY is_valid_event
    """)
    
    validity_stats = cursor.fetchall()
    for is_valid, count in validity_stats:
        status = "Valid" if is_valid else "Invalid"
        print(f"  {status}: {count} events")
    
    # Show events by platform detection
    print(f"\n🌐 PLATFORM DETECTION:")
    cursor.execute("""
        SELECT is_platform_page, COUNT(*) as count
        FROM events_500 
        WHERE domain = 'meetup.com'
        GROUP BY is_platform_page
    """)
    
    platform_stats = cursor.fetchall()
    for is_platform, count in platform_stats:
        status = "Platform Page" if is_platform else "Not Platform"
        print(f"  {status}: {count} events")
    
    conn.close()

if __name__ == "__main__":
    analyze_meetup_events() 