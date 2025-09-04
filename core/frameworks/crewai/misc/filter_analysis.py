#!/usr/bin/env python3
"""
Filter analysis - mark events as invalid/duplicates/platform and provide clean breakdown
"""

import sqlite3

def add_filter_column():
    """Add filter column to mark events for elimination"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    # Check if column exists
    cursor.execute("PRAGMA table_info(events_500)")
    columns = [column[1] for column in cursor.fetchall()]
    
    if 'filter_category' not in columns:
        try:
            cursor.execute("""
                ALTER TABLE events_500 
                ADD COLUMN filter_category TEXT
            """)
            print("✅ Added filter_category column")
        except sqlite3.OperationalError as e:
            print(f"⚠️  Could not add column: {e}")
            return
    else:
        print("ℹ️  Column filter_category already exists")
    
    conn.commit()
    conn.close()

def categorize_events():
    """Categorize events for filtering"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔍 Categorizing events for filtering...")
    
    # 1. Mark invalid events
    cursor.execute("""
        UPDATE events_500 
        SET filter_category = 'invalid'
        WHERE is_valid_event = FALSE
    """)
    invalid_count = cursor.rowcount
    print(f"  Marked {invalid_count} events as 'invalid'")
    
    # 2. Mark platform pages (but not invalid ones)
    cursor.execute("""
        UPDATE events_500 
        SET filter_category = 'platform_page'
        WHERE is_platform_page = TRUE 
        AND filter_category IS NULL
    """)
    platform_count = cursor.rowcount
    print(f"  Marked {platform_count} events as 'platform_page'")
    
    # 3. Mark duplicates (but not invalid or platform ones)
    cursor.execute("""
        UPDATE events_500 
        SET filter_category = 'duplicate'
        WHERE duplicate_group_id IS NOT NULL 
        AND filter_category IS NULL
    """)
    duplicate_count = cursor.rowcount
    print(f"  Marked {duplicate_count} events as 'duplicate'")
    
    # 4. Mark keepers (unique, valid, not platform pages)
    cursor.execute("""
        UPDATE events_500 
        SET filter_category = 'keeper'
        WHERE duplicate_group_id IS NULL 
        AND is_valid_event = TRUE 
        AND is_platform_page = FALSE
        AND filter_category IS NULL
    """)
    keeper_count = cursor.rowcount
    print(f"  Marked {keeper_count} events as 'keeper'")
    
    conn.commit()
    conn.close()
    
    print(f"✅ Categorization complete!")

def show_filter_analysis():
    """Show comprehensive filter analysis"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print(f"\n📊 FILTER ANALYSIS BREAKDOWN")
    print("="*50)
    
    # Count by filter category
    cursor.execute("SELECT filter_category, COUNT(*) FROM events_500 GROUP BY filter_category ORDER BY COUNT(*) DESC")
    categories = cursor.fetchall()
    
    total_count = 0
    for category, count in categories:
        print(f"  {category.upper()}: {count} events")
        total_count += count
    
    print(f"  TOTAL: {total_count} events")
    
    # Detailed breakdown
    print(f"\n🔍 DETAILED BREAKDOWN:")
    
    # Invalid events breakdown
    cursor.execute("""
        SELECT COUNT(*) FROM events_500 
        WHERE filter_category = 'invalid'
        AND platform_name IS NULL 
        AND has_future_date = FALSE 
        AND event_date IS NULL 
        AND event_location IS NULL 
        AND event_type IS NULL
    """)
    null_invalid = cursor.fetchone()[0]
    print(f"  Invalid (completely null): {null_invalid}")
    
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE filter_category = 'invalid'")
    total_invalid = cursor.fetchone()[0]
    print(f"  Invalid (with some data): {total_invalid - null_invalid}")
    
    # Platform pages breakdown
    cursor.execute("SELECT platform_name, COUNT(*) FROM events_500 WHERE filter_category = 'platform_page' GROUP BY platform_name ORDER BY COUNT(*) DESC")
    platforms = cursor.fetchall()
    print(f"\n  Platform pages by platform:")
    for platform, count in platforms:
        print(f"    {platform}: {count}")
    
    # Duplicate breakdown
    cursor.execute("SELECT COUNT(DISTINCT duplicate_group_id) FROM events_500 WHERE filter_category = 'duplicate'")
    duplicate_groups = cursor.fetchone()[0]
    print(f"\n  Duplicate groups: {duplicate_groups}")
    
    # Keeper breakdown
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE filter_category = 'keeper' AND is_after_july_22_2025 = TRUE")
    future_keepers = cursor.fetchone()[0]
    print(f"\n  Keepers (future events): {future_keepers}")
    
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE filter_category = 'keeper' AND has_future_date = TRUE")
    all_future_keepers = cursor.fetchone()[0]
    print(f"  Keepers (any future date): {all_future_keepers}")
    
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE filter_category = 'keeper' AND has_future_date = FALSE")
    past_keepers = cursor.fetchone()[0]
    print(f"  Keepers (past events): {past_keepers}")
    
    # Event types in keepers
    cursor.execute("SELECT event_type, COUNT(*) FROM events_500 WHERE filter_category = 'keeper' AND event_type IS NOT NULL GROUP BY event_type ORDER BY COUNT(*) DESC")
    keeper_types = cursor.fetchall()
    print(f"\n  Keeper event types:")
    for event_type, count in keeper_types:
        print(f"    {event_type}: {count}")
    
    # Sample data
    print(f"\n🔍 SAMPLE DATA:")
    
    # Sample keepers
    cursor.execute("""
        SELECT id, title, event_type, has_future_date, is_after_july_22_2025
        FROM events_500 
        WHERE filter_category = 'keeper'
        LIMIT 5
    """)
    print(f"\n  Sample keepers:")
    for record_id, title, event_type, has_future, after_july_22 in cursor.fetchall():
        print(f"    ID {record_id}: {title[:50]}... | Type: {event_type} | Future: {has_future} | After July 22: {after_july_22}")
    
    # Sample duplicates
    cursor.execute("""
        SELECT id, title, duplicate_group_id, event_type
        FROM events_500 
        WHERE filter_category = 'duplicate'
        LIMIT 5
    """)
    print(f"\n  Sample duplicates:")
    for record_id, title, group_id, event_type in cursor.fetchall():
        print(f"    ID {record_id}: {title[:50]}... | Group: {group_id} | Type: {event_type}")
    
    conn.close()

def show_elimination_summary():
    """Show what gets eliminated vs kept"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print(f"\n🗑️  ELIMINATION SUMMARY")
    print("="*40)
    
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE filter_category IN ('invalid', 'platform_page', 'duplicate')")
    eliminated = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE filter_category = 'keeper'")
    kept = cursor.fetchone()[0]
    
    print(f"  ELIMINATED: {eliminated} events")
    print(f"  KEPT: {kept} events")
    print(f"  REDUCTION: {eliminated/(eliminated+kept)*100:.1f}%")
    
    # Future events breakdown
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE filter_category = 'keeper' AND is_after_july_22_2025 = TRUE")
    future_kept = cursor.fetchone()[0]
    
    print(f"\n  Future events kept: {future_kept}")
    print(f"  Past events kept: {kept - future_kept}")
    
    conn.close()

if __name__ == "__main__":
    print("🚀 Starting filter analysis...")
    
    # Step 1: Add filter column
    add_filter_column()
    
    # Step 2: Categorize events
    categorize_events()
    
    # Step 3: Show analysis
    show_filter_analysis()
    
    # Step 4: Show elimination summary
    show_elimination_summary()
    
    print("\n✅ Filter analysis complete!") 