#!/usr/bin/env python3
"""
Fix duplicate logic - keep one representative from each duplicate group
"""

import sqlite3

def fix_duplicate_keepers():
    """Keep one representative from each duplicate group"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔧 Fixing duplicate logic...")
    
    # Get all duplicate groups
    cursor.execute("""
        SELECT DISTINCT duplicate_group_id 
        FROM events_500 
        WHERE duplicate_group_id IS NOT NULL 
        AND filter_category = 'duplicate'
        ORDER BY duplicate_group_id
    """)
    duplicate_groups = cursor.fetchall()
    
    print(f"Found {len(duplicate_groups)} duplicate groups to fix")
    
    # For each duplicate group, keep the first event as a keeper
    for (group_id,) in duplicate_groups:
        # Get the first event from this group (lowest ID)
        cursor.execute("""
            SELECT id FROM events_500 
            WHERE duplicate_group_id = ? 
            ORDER BY id 
            LIMIT 1
        """, (group_id,))
        
        result = cursor.fetchone()
        if result:
            event_id = result[0]
            
            # Mark this event as keeper instead of duplicate
            cursor.execute("""
                UPDATE events_500 
                SET filter_category = 'keeper'
                WHERE id = ?
            """, (event_id,))
    
    conn.commit()
    conn.close()
    
    print("✅ Fixed duplicate logic - kept one representative from each group")

def show_fixed_analysis():
    """Show analysis after fixing duplicates"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print(f"\n📊 FIXED FILTER ANALYSIS")
    print("="*40)
    
    # Count by filter category
    cursor.execute("SELECT filter_category, COUNT(*) FROM events_500 GROUP BY filter_category ORDER BY COUNT(*) DESC")
    categories = cursor.fetchall()
    
    for category, count in categories:
        print(f"  {category.upper()}: {count} events")
    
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
    
    # Show sample keepers
    cursor.execute("""
        SELECT id, title, event_type, has_future_date, is_after_july_22_2025, duplicate_group_id
        FROM events_500 
        WHERE filter_category = 'keeper'
        ORDER BY is_after_july_22_2025 DESC, has_future_date DESC
        LIMIT 10
    """)
    
    print(f"\n🔍 SAMPLE KEEPERS:")
    for record_id, title, event_type, has_future, after_july_22, dup_group in cursor.fetchall():
        dup_info = f" (Group {dup_group})" if dup_group else " (Unique)"
        print(f"  ID {record_id}: {title[:50]}... | Type: {event_type} | Future: {has_future} | After July 22: {after_july_22}{dup_info}")
    
    conn.close()

if __name__ == "__main__":
    print("🚀 Fixing duplicate logic...")
    
    # Step 1: Fix duplicate logic
    fix_duplicate_keepers()
    
    # Step 2: Show fixed analysis
    show_fixed_analysis()
    
    print("\n✅ Duplicate logic fixed!") 