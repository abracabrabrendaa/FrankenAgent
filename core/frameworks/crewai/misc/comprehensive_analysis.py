#!/usr/bin/env python3
"""
Comprehensive analysis of the events_500 table
Break down all data to understand what we have
"""

import sqlite3

def comprehensive_analysis():
    """Run comprehensive analysis of the events table"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔍 COMPREHENSIVE EVENTS TABLE ANALYSIS")
    print("="*60)
    
    # 1. Basic counts
    cursor.execute("SELECT COUNT(*) FROM events_500")
    total_count = cursor.fetchone()[0]
    print(f"\n📊 TOTAL RECORDS: {total_count}")
    
    # 2. Duplicate analysis
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE duplicate_group_id IS NULL")
    unique_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE duplicate_group_id IS NOT NULL")
    duplicate_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(DISTINCT duplicate_group_id) FROM events_500 WHERE duplicate_group_id IS NOT NULL")
    duplicate_groups = cursor.fetchone()[0]
    
    print(f"\n🔄 DUPLICATE ANALYSIS:")
    print(f"  Unique events: {unique_count}")
    print(f"  Duplicate events: {duplicate_count}")
    print(f"  Duplicate groups: {duplicate_groups}")
    print(f"  Total unique events: {unique_count + duplicate_groups}")
    
    # 3. Validity analysis
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_valid_event = TRUE")
    valid_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_valid_event = FALSE")
    invalid_count = cursor.fetchone()[0]
    
    print(f"\n✅ VALIDITY ANALYSIS:")
    print(f"  Valid events: {valid_count}")
    print(f"  Invalid events: {invalid_count}")
    
    # 4. The 19 completely null invalid events
    cursor.execute("""
        SELECT COUNT(*) FROM events_500 
        WHERE is_valid_event = FALSE 
        AND platform_name IS NULL 
        AND has_future_date = FALSE 
        AND event_date IS NULL 
        AND event_location IS NULL 
        AND event_type IS NULL
    """)
    null_invalid_count = cursor.fetchone()[0]
    print(f"  Completely null invalid events: {null_invalid_count}")
    
    # 5. Platform analysis
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_platform_page = TRUE")
    platform_pages = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE platform_name IS NOT NULL")
    platform_events = cursor.fetchone()[0]
    
    print(f"\n🌐 PLATFORM ANALYSIS:")
    print(f"  Platform pages (not events): {platform_pages}")
    print(f"  Events from platforms: {platform_events}")
    
    # 6. Date analysis
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE has_future_date = TRUE")
    future_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_after_july_22_2025 = TRUE")
    after_july_22_count = cursor.fetchone()[0]
    
    print(f"\n📅 DATE ANALYSIS:")
    print(f"  Events with future dates (2025/2026): {future_count}")
    print(f"  Events after July 22nd, 2025: {after_july_22_count}")
    
    # 7. 2025 breakdown
    cursor.execute("SELECT event_date, COUNT(*) FROM events_500 WHERE has_future_date = TRUE GROUP BY event_date ORDER BY COUNT(*) DESC")
    date_breakdown = cursor.fetchall()
    
    print(f"\n📅 2025 DATE BREAKDOWN:")
    for date, count in date_breakdown:
        print(f"  {date}: {count} events")
    
    # 8. Event type analysis
    cursor.execute("SELECT event_type, COUNT(*) FROM events_500 WHERE event_type IS NOT NULL GROUP BY event_type ORDER BY COUNT(*) DESC")
    event_types = cursor.fetchall()
    
    print(f"\n🎯 EVENT TYPE ANALYSIS:")
    for event_type, count in event_types:
        print(f"  {event_type}: {count} events")
    
    # 9. Location analysis
    cursor.execute("SELECT event_location, COUNT(*) FROM events_500 WHERE event_location IS NOT NULL GROUP BY event_location ORDER BY COUNT(*) DESC")
    locations = cursor.fetchall()
    
    print(f"\n📍 LOCATION ANALYSIS:")
    for location, count in locations:
        print(f"  {location}: {count} events")
    
    # 10. No data analysis
    cursor.execute("""
        SELECT COUNT(*) FROM events_500 
        WHERE platform_name IS NULL 
        AND has_future_date = FALSE 
        AND event_date IS NULL 
        AND event_location IS NULL 
        AND event_type IS NULL
    """)
    no_data_count = cursor.fetchone()[0]
    print(f"\n❓ NO DATA ANALYSIS:")
    print(f"  Events with no enrichment data: {no_data_count}")
    
    # 11. Unique valid future events
    cursor.execute("""
        SELECT COUNT(*) FROM events_500 
        WHERE duplicate_group_id IS NULL 
        AND is_valid_event = TRUE 
        AND is_after_july_22_2025 = TRUE
    """)
    unique_valid_future = cursor.fetchone()[0]
    
    cursor.execute("""
        SELECT COUNT(DISTINCT duplicate_group_id) 
        FROM events_500 
        WHERE duplicate_group_id IS NOT NULL 
        AND is_valid_event = TRUE 
        AND is_after_july_22_2025 = TRUE
    """)
    duplicate_groups_future = cursor.fetchone()[0]
    
    total_unique_future = unique_valid_future + duplicate_groups_future
    
    print(f"\n🚀 UNIQUE VALID FUTURE EVENTS:")
    print(f"  Standalone unique: {unique_valid_future}")
    print(f"  From duplicate groups: {duplicate_groups_future}")
    print(f"  Total unique valid future: {total_unique_future}")
    
    # 12. Sample of each category
    print(f"\n🔍 SAMPLE DATA:")
    
    # Sample unique valid future events
    cursor.execute("""
        SELECT id, title, event_type, platform_name
        FROM events_500 
        WHERE duplicate_group_id IS NULL 
        AND is_valid_event = TRUE 
        AND is_after_july_22_2025 = TRUE
        LIMIT 3
    """)
    print(f"\n  Sample unique valid future events:")
    for record_id, title, event_type, platform in cursor.fetchall():
        print(f"    ID {record_id}: {title[:50]}... | Type: {event_type} | Platform: {platform}")
    
    # Sample platform pages
    cursor.execute("""
        SELECT id, title, platform_name
        FROM events_500 
        WHERE is_platform_page = TRUE
        LIMIT 3
    """)
    print(f"\n  Sample platform pages:")
    for record_id, title, platform in cursor.fetchall():
        print(f"    ID {record_id}: {title[:50]}... | Platform: {platform}")
    
    # Sample null invalid events
    cursor.execute("""
        SELECT id, title, url
        FROM events_500 
        WHERE is_valid_event = FALSE 
        AND platform_name IS NULL 
        AND has_future_date = FALSE 
        AND event_date IS NULL 
        AND event_location IS NULL 
        AND event_type IS NULL
        LIMIT 3
    """)
    print(f"\n  Sample null invalid events:")
    for record_id, title, url in cursor.fetchall():
        print(f"    ID {record_id}: {title[:50]}... | URL: {url[:50]}...")
    
    conn.close()

if __name__ == "__main__":
    comprehensive_analysis() 