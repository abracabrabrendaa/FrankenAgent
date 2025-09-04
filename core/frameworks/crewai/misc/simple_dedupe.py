#!/usr/bin/env python3
"""
Simple duplicate detection for events_500 database
Adds duplicate_group_id column and identifies events with identical URLs
"""

import sqlite3
from collections import defaultdict

def add_duplicate_column():
    """Add duplicate_group_id column to events_500 table"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    try:
        # Add duplicate_group_id column if it doesn't exist
        cursor.execute("""
            ALTER TABLE events_500 
            ADD COLUMN duplicate_group_id INTEGER
        """)
        print("✅ Added duplicate_group_id column")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("ℹ️  duplicate_group_id column already exists")
        else:
            raise e
    
    conn.commit()
    conn.close()

def detect_duplicates():
    """Detect duplicates based on identical URLs"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    # Get all records with id and url
    cursor.execute("SELECT id, url FROM events_500")
    records = cursor.fetchall()
    
    print(f"📊 Analyzing {len(records)} records for duplicates...")
    
    # Group by URL
    url_groups = defaultdict(list)
    for record_id, url in records:
        url_groups[url].append(record_id)
    
    # Find groups with more than 1 record (duplicates)
    duplicate_groups = {url: ids for url, ids in url_groups.items() if len(ids) > 1}
    
    print(f"🔍 Found {len(duplicate_groups)} duplicate groups")
    
    # Assign duplicate_group_id
    group_id = 1
    for url, record_ids in duplicate_groups.items():
        print(f"  Group {group_id}: {len(record_ids)} duplicates - {url[:60]}...")
        
        # Update all records in this group
        for record_id in record_ids:
            cursor.execute("""
                UPDATE events_500 
                SET duplicate_group_id = ? 
                WHERE id = ?
            """, (group_id, record_id))
        
        group_id += 1
    
    # Count results
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE duplicate_group_id IS NOT NULL")
    duplicate_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE duplicate_group_id IS NULL")
    unique_count = cursor.fetchone()[0]
    
    print(f"\n📈 RESULTS:")
    print(f"  Unique events: {unique_count}")
    print(f"  Duplicate events: {duplicate_count}")
    print(f"  Total events: {len(records)}")
    
    conn.commit()
    conn.close()

def show_summary():
    """Show summary of duplicate detection results"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    # Count by duplicate status
    cursor.execute("""
        SELECT 
            CASE 
                WHEN duplicate_group_id IS NULL THEN 'Unique'
                ELSE 'Duplicate'
            END as status,
            COUNT(*) as count
        FROM events_500 
        GROUP BY status
    """)
    
    print("\n📊 DUPLICATE SUMMARY:")
    print("="*40)
    for status, count in cursor.fetchall():
        print(f"  {status}: {count}")
    
    # Show some duplicate groups
    cursor.execute("""
        SELECT duplicate_group_id, COUNT(*) as count
        FROM events_500 
        WHERE duplicate_group_id IS NOT NULL
        GROUP BY duplicate_group_id
        ORDER BY count DESC
        LIMIT 5
    """)
    
    print("\n🔍 TOP DUPLICATE GROUPS:")
    print("="*40)
    for group_id, count in cursor.fetchall():
        print(f"  Group {group_id}: {count} duplicates")
    
    conn.close()

if __name__ == "__main__":
    print("🚀 Starting simple duplicate detection...")
    
    # Step 1: Add column
    add_duplicate_column()
    
    # Step 2: Detect duplicates
    detect_duplicates()
    
    # Step 3: Show summary
    show_summary()
    
    print("\n✅ Duplicate detection complete!") 