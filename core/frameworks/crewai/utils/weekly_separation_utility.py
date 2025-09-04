#!/usr/bin/env python3
"""
Weekly separation utility - separates events by timeframe
"""

import sqlite3
import os
from datetime import datetime, timedelta

def separate_events_by_week(focus_weeks=1, visibility_weeks=2):
    """
    Separate events by weekly timeframe
    - temp_events.db: Events within next N weeks (for scoring + visibility)
    - storage_events.db: Events beyond N weeks
    """
    
    # Get absolute paths from project root
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    temp_db_path = os.path.join(project_root, "crew_core", "data", "temp_events.db")
    storage_db_path = os.path.join(project_root, "crew_core", "data", "storage_events.db")
    
    if not os.path.exists(temp_db_path):
        print(f"❌ Temp database not found: {temp_db_path}")
        return False
    
    # Calculate date ranges
    today = datetime.now()
    focus_cutoff = today + timedelta(weeks=focus_weeks)
    visibility_cutoff = today + timedelta(weeks=visibility_weeks)
    
    focus_cutoff_str = focus_cutoff.strftime('%Y-%m-%d')
    visibility_cutoff_str = visibility_cutoff.strftime('%Y-%m-%d')
    today_str = today.strftime('%Y-%m-%d')
    
    print(f"📅 WEEKLY SEPARATION")
    print(f"Today: {today_str}")
    print(f"Focus week (scoring): {today_str} to {focus_cutoff_str} ({focus_weeks} week ahead)")
    print(f"Visibility week: {focus_cutoff_str} to {visibility_cutoff_str} ({visibility_weeks} weeks ahead)")
    
    # Create storage database if it doesn't exist
    if not os.path.exists(storage_db_path):
        print(f"📁 Creating storage database: {storage_db_path}")
        with sqlite3.connect(storage_db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT,
                    date TEXT,
                    normalized_date TEXT,
                    time TEXT,
                    location TEXT,
                    event_url TEXT,
                    price TEXT,
                    platform TEXT,
                    source_url TEXT,
                    raw_data TEXT,
                    event_type TEXT DEFAULT 'unknown'
                )
            """)
            conn.commit()
    else:
        # Check if event_type column exists, add it if missing
        print(f"📁 Checking storage database schema: {storage_db_path}")
        with sqlite3.connect(storage_db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(events)")
            columns = [col[1] for col in cursor.fetchall()]
            
            if 'event_type' not in columns:
                print("📊 Adding missing event_type column to storage database")
                cursor.execute("ALTER TABLE events ADD COLUMN event_type TEXT DEFAULT 'unknown'")
                conn.commit()
            else:
                print("✅ Storage database schema is correct")
    
    # Connect to both databases
    temp_conn = sqlite3.connect(temp_db_path)
    storage_conn = sqlite3.connect(storage_db_path)
    
    temp_cursor = temp_conn.cursor()
    storage_cursor = storage_conn.cursor()
    
    # Get all events from temp database
    temp_cursor.execute("SELECT id, title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type FROM events ORDER BY id")
    all_events = temp_cursor.fetchall()
    
    print(f"🔍 Analyzing {len(all_events)} events...")
    
    focus_week_events = []
    visibility_week_events = []
    storage_only_events = []
    past_events = []
    
    for event in all_events:
        event_id, title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type = event
        
        if normalized_date:
            # Focus week (today to 7 days ahead) - for LLM scoring
            if normalized_date >= today_str and normalized_date <= focus_cutoff_str:
                focus_week_events.append(event)
            # Visibility week (8-14 days ahead) - for reporting + storage
            elif normalized_date > focus_cutoff_str and normalized_date <= visibility_cutoff_str:
                visibility_week_events.append(event)
            # Storage only (> 14 days ahead)
            elif normalized_date > visibility_cutoff_str:
                storage_only_events.append(event)
            # Past events - exclude from all categories
            else:
                past_events.append(event)
                print(f"🚫 Excluding past event: {title} ({normalized_date})")
        else:
            # Events without dates go to focus week
            focus_week_events.append(event)
    
    print(f"📊 Results:")
    print(f"  Focus week ({today_str} to {focus_cutoff_str}): {len(focus_week_events)} events")
    print(f"  Visibility week ({focus_cutoff_str} to {visibility_cutoff_str}): {len(visibility_week_events)} events")
    print(f"  Storage only (> {visibility_cutoff_str}): {len(storage_only_events)} events")
    print(f"  🚫 Past events excluded: {len(past_events)} events")
    
    # Clear temp database and add focus + visibility week events
    temp_cursor.execute("DELETE FROM events")
    
    # Add focus week events (for LLM scoring)
    for event in focus_week_events:
        temp_cursor.execute("""
            INSERT INTO events (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, event[1:])  # Skip the id field (11 values)
    
    # Add visibility week events (for reporting)
    for event in visibility_week_events:
        temp_cursor.execute("""
            INSERT INTO events (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, event[1:])  # Skip the id field (11 values)
    
    # Add visibility week events to storage (with deduplication check)
    visibility_added = 0
    visibility_duplicates = 0
    for event in visibility_week_events:
        title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type = event[1:]
        
        # Check if event already exists in storage (avoid duplicates)
        storage_cursor.execute("""
            SELECT id FROM events 
            WHERE title = ? AND normalized_date = ? AND platform = ?
        """, (title, normalized_date, platform))
        
        if not storage_cursor.fetchone():
            storage_cursor.execute("""
                INSERT INTO events (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type))
            visibility_added += 1
        else:
            visibility_duplicates += 1
    
    # Add storage-only events to storage database (with deduplication check)
    storage_added = 0
    storage_duplicates = 0
    for event in storage_only_events:
        title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type = event[1:]
        
        # Check if event already exists in storage (avoid duplicates)
        storage_cursor.execute("""
            SELECT id FROM events 
            WHERE title = ? AND normalized_date = ? AND platform = ?
        """, (title, normalized_date, platform))
        
        if not storage_cursor.fetchone():
            storage_cursor.execute("""
                INSERT INTO events (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type))
            storage_added += 1
        else:
            storage_duplicates += 1
    
    temp_conn.commit()
    storage_conn.commit()
    
    # Show final counts
    temp_cursor.execute("SELECT COUNT(*) FROM events")
    temp_count = temp_cursor.fetchone()[0]
    
    storage_cursor.execute("SELECT COUNT(*) FROM events")
    storage_count = storage_cursor.fetchone()[0]
    
    print(f"✅ Separation complete!")
    print(f"  temp_events.db: {temp_count} events")
    print(f"  storage_events.db: {storage_count} events")
    print(f"  📊 Storage deduplication results:")
    print(f"    Visibility week: {visibility_added} added, {visibility_duplicates} duplicates skipped")
    print(f"    Storage only: {storage_added} added, {storage_duplicates} duplicates skipped")
    
    # Show past events that were excluded
    if past_events:
        print(f"\n🚫 PAST EVENTS EXCLUDED ({len(past_events)}):")
        for event in past_events[:5]:  # Show first 5
            title = event[1][:50] + "..." if len(event[1]) > 50 else event[1]
            print(f"  • {title} ({event[3]})")
        if len(past_events) > 5:
            print(f"    ... and {len(past_events) - 5} more past events")
    
    temp_conn.close()
    storage_conn.close()
    
    return True

def show_weekly_summary():
    """Show summary of current week events"""
    
    # Get absolute paths from project root
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    temp_db_path = os.path.join(project_root, "crew_core", "data", "temp_events.db")
    
    if not os.path.exists(temp_db_path):
        print(f"❌ Temp database not found: {temp_db_path}")
        return
    
    with sqlite3.connect(temp_db_path) as conn:
        cursor = conn.cursor()
        
        # Total count
        cursor.execute("SELECT COUNT(*) FROM events")
        total_count = cursor.fetchone()[0]
        
        # Date breakdown
        cursor.execute("SELECT normalized_date, COUNT(*) FROM events WHERE normalized_date != '' GROUP BY normalized_date ORDER BY normalized_date")
        date_counts = cursor.fetchall()
        
        # Platform breakdown
        cursor.execute("SELECT platform, COUNT(*) FROM events GROUP BY platform")
        platform_counts = cursor.fetchall()
        
        print(f"📊 CURRENT WEEK SUMMARY")
        print(f"Total events: {total_count}")
        
        print(f"\nPlatform breakdown:")
        for platform, count in platform_counts:
            print(f"  {platform}: {count}")
        
        print(f"\nDate breakdown:")
        for date, count in date_counts:
            print(f"  {date}: {count} events")

def get_focus_week_events():
    """Get events for the focus week (next 7 days) for LLM scoring"""
    
    # Get absolute paths from project root
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    temp_db_path = os.path.join(project_root, "crew_core", "data", "temp_events.db")
    
    if not os.path.exists(temp_db_path):
        print(f"❌ Temp database not found: {temp_db_path}")
        return []
    
    # Calculate focus week cutoff (next 7 days)
    today = datetime.now()
    focus_cutoff = today + timedelta(weeks=1)
    focus_cutoff_str = focus_cutoff.strftime('%Y-%m-%d')
    today_str = today.strftime('%Y-%m-%d')
    
    with sqlite3.connect(temp_db_path) as conn:
        cursor = conn.cursor()
        
        # Get events within focus week (today to 7 days ahead)
        cursor.execute("""
            SELECT id, title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data 
            FROM events 
            WHERE normalized_date >= ? AND normalized_date <= ? 
            ORDER BY normalized_date, title
        """, (today_str, focus_cutoff_str))
        
        focus_events = cursor.fetchall()
        
        print(f"🎯 FOCUS WEEK EVENTS ({today_str} to {focus_cutoff_str}): {len(focus_events)} events")
        
        return focus_events

if __name__ == "__main__":
    # Separate events (1 week focus, 2 weeks visibility)
    success = separate_events_by_week(focus_weeks=1, visibility_weeks=2)
    
    if success:
        print(f"\n📋 CURRENT WEEK EVENTS:")
        show_weekly_summary() 