#!/usr/bin/env python3
"""
Add singular_domain column to events_500 database
Marks events as 1 if they're from singular domains, 0 if from grouped domains
"""

import sqlite3
from collections import defaultdict

def add_singular_domain_column():
    """Add singular_domain column to events_500 table"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔍 ADDING SINGULAR DOMAIN COLUMN")
    print("="*60)
    
    # Add singular_domain column if it doesn't exist
    try:
        cursor.execute("""
            ALTER TABLE events_500 
            ADD COLUMN singular_domain INTEGER DEFAULT 0
        """)
        print("✅ Added singular_domain column")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("ℹ️  singular_domain column already exists")
        else:
            raise e
    
    conn.commit()
    
    # Get all keeper events with their domain information
    cursor.execute("""
        SELECT id, domain_group, filter_category
        FROM events_500 
        WHERE filter_category = 'keeper'
        ORDER BY domain_group_id, id
    """)
    
    keeper_events = cursor.fetchall()
    print(f"Retrieved {len(keeper_events)} keeper events")
    
    # Group by domain_group to identify singular vs. grouped domains
    domain_groups = defaultdict(list)
    for event in keeper_events:
        record_id, domain_group, filter_category = event
        domain_groups[domain_group].append(record_id)
    
    print(f"Found {len(domain_groups)} domain groups")
    
    # Identify platform sources (these are grouped domains)
    platform_sources = {
        'eventbrite.com': 'Eventbrite',
        'meetup.com': 'Meetup', 
        'luma.com': 'Luma',
        'lu.ma': 'Luma'
    }
    
    # Mark events as singular (1) or grouped (0)
    singular_count = 0
    grouped_count = 0
    
    for domain_group, record_ids in domain_groups.items():
        if len(record_ids) == 1:
            # Singular domain
            record_id = record_ids[0]
            cursor.execute("""
                UPDATE events_500 
                SET singular_domain = 1 
                WHERE id = ?
            """, (record_id,))
            singular_count += 1
        else:
            # Grouped domain (multiple events from same domain)
            for record_id in record_ids:
                cursor.execute("""
                    UPDATE events_500 
                    SET singular_domain = 0 
                    WHERE id = ?
                """, (record_id,))
            grouped_count += len(record_ids)
    
    # Also mark non-keeper events as 0 (grouped)
    cursor.execute("""
        UPDATE events_500 
        SET singular_domain = 0 
        WHERE filter_category != 'keeper'
    """)
    
    non_keeper_count = cursor.rowcount
    
    conn.commit()
    
    print(f"\n📊 RESULTS:")
    print(f"  Singular domains (1): {singular_count} events")
    print(f"  Grouped domains (0): {grouped_count} events")
    print(f"  Non-keeper events (0): {non_keeper_count} events")
    
    # Verify the results
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE singular_domain = 1")
    singular_verify = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE singular_domain = 0")
    grouped_verify = cursor.fetchone()[0]
    
    print(f"\n✅ VERIFICATION:")
    print(f"  Events marked as singular (1): {singular_verify}")
    print(f"  Events marked as grouped (0): {grouped_verify}")
    print(f"  Total events: {singular_verify + grouped_verify}")
    
    # Show sample singular domain events
    print(f"\n🔹 SAMPLE SINGULAR DOMAIN EVENTS:")
    cursor.execute("""
        SELECT id, title, domain, domain_group
        FROM events_500 
        WHERE singular_domain = 1
        LIMIT 10
    """)
    
    for record_id, title, domain, domain_group in cursor.fetchall():
        print(f"  ID {record_id}: {domain} - {title[:50]}...")
    
    # Show sample grouped domain events
    print(f"\n🔗 SAMPLE GROUPED DOMAIN EVENTS:")
    cursor.execute("""
        SELECT id, title, domain, domain_group
        FROM events_500 
        WHERE singular_domain = 0 AND filter_category = 'keeper'
        LIMIT 10
    """)
    
    for record_id, title, domain, domain_group in cursor.fetchall():
        print(f"  ID {record_id}: {domain} - {title[:50]}...")
    
    conn.close()
    
    print(f"\n🎯 NEXT STEPS:")
    print(f"  • Use 'singular_domain = 1' to filter direct URL events")
    print(f"  • Use 'singular_domain = 0' to filter platform/grouped events")
    print(f"  • Column ready for GUI filtering")

def show_filtering_examples():
    """Show examples of how to filter using the new column"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print(f"\n🔍 FILTERING EXAMPLES:")
    print("="*60)
    
    # Example 1: Get all singular domain events
    cursor.execute("""
        SELECT COUNT(*) 
        FROM events_500 
        WHERE singular_domain = 1 AND filter_category = 'keeper'
    """)
    singular_keepers = cursor.fetchone()[0]
    print(f"1. Singular domain keepers: {singular_keepers} events")
    print("   SQL: WHERE singular_domain = 1 AND filter_category = 'keeper'")
    
    # Example 2: Get all grouped domain events
    cursor.execute("""
        SELECT COUNT(*) 
        FROM events_500 
        WHERE singular_domain = 0 AND filter_category = 'keeper'
    """)
    grouped_keepers = cursor.fetchone()[0]
    print(f"2. Grouped domain keepers: {grouped_keepers} events")
    print("   SQL: WHERE singular_domain = 0 AND filter_category = 'keeper'")
    
    # Example 3: Get Eventbrite events (grouped)
    cursor.execute("""
        SELECT COUNT(*) 
        FROM events_500 
        WHERE singular_domain = 0 AND domain LIKE '%eventbrite%'
    """)
    eventbrite_count = cursor.fetchone()[0]
    print(f"3. Eventbrite events: {eventbrite_count} events")
    print("   SQL: WHERE singular_domain = 0 AND domain LIKE '%eventbrite%'")
    
    # Example 4: Get direct URL events with future dates
    cursor.execute("""
        SELECT COUNT(*) 
        FROM events_500 
        WHERE singular_domain = 1 AND has_future_date = 1
    """)
    future_singular = cursor.fetchone()[0]
    print(f"4. Future singular domain events: {future_singular} events")
    print("   SQL: WHERE singular_domain = 1 AND has_future_date = 1")
    
    conn.close()

if __name__ == "__main__":
    add_singular_domain_column()
    show_filtering_examples() 