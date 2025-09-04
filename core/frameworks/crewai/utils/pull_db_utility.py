#!/usr/bin/env python3
"""
Pull Database Utility
Pulls focus week events back from storage_events.db to temp_events.db
"""

import sqlite3
import os
from datetime import datetime, timedelta

def pull_focus_week_from_storage():
    """Pull focus week events (≤7 days) from storage back to temp database"""
    
    print("📥 PULLING FOCUS WEEK EVENTS FROM STORAGE")
    print("=" * 50)
    print("🛡️ SAFE MODE: Storage database is read-only, no data will be lost")
    
    # Get absolute paths from project root
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    storage_db_path = os.path.join(project_root, "crew_core", "data", "storage_events.db")
    temp_db_path = os.path.join(project_root, "crew_core", "data", "temp_events.db")
    
    # Check if storage database exists
    if not os.path.exists(storage_db_path):
        print(f"❌ Storage database not found: {storage_db_path}")
        return False
    
    # Calculate focus week cutoff (next 7 days)
    today = datetime.now()
    focus_cutoff = today + timedelta(days=7)
    focus_cutoff_str = focus_cutoff.strftime('%Y-%m-%d')
    
    print(f"📅 Today: {today.strftime('%Y-%m-%d')}")
    print(f"📅 Focus week cutoff: {focus_cutoff_str}")
    
    try:
        with sqlite3.connect(storage_db_path) as storage_conn:
            storage_cursor = storage_conn.cursor()
            
            # Check what columns exist in storage database
            storage_cursor.execute("PRAGMA table_info(events)")
            columns = [col[1] for col in storage_cursor.fetchall()]
            
            print(f"📋 Storage database columns: {columns}")
            
            # Build SELECT query based on available columns
            if 'keyword_score' in columns:
                select_query = """
                    SELECT title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type, keyword_score
                    FROM events 
                    WHERE normalized_date <= ? 
                    ORDER BY normalized_date, title
                """
            else:
                # keyword_score column doesn't exist, use default value
                select_query = """
                    SELECT title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type
                    FROM events 
                    WHERE normalized_date <= ? 
                    ORDER BY normalized_date, title
                """
            
            storage_cursor.execute(select_query, (focus_cutoff_str,))
            focus_events = storage_cursor.fetchall()
            
            if not focus_events:
                print("📭 No focus week events found in storage")
                return True
            
            print(f"📋 Found {len(focus_events)} focus week events in storage")
            
            # Insert into temp database
            with sqlite3.connect(temp_db_path) as temp_conn:
                temp_cursor = temp_conn.cursor()
                
                # Ensure temp database has the right schema - SAFE approach
                # First check if temp table exists and what columns it has
                temp_cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='events'")
                table_exists = temp_cursor.fetchone()
                
                if table_exists:
                    # Check existing columns
                    temp_cursor.execute("PRAGMA table_info(events)")
                    temp_columns = [col[1] for col in temp_cursor.fetchall()]
                    print(f"📋 Existing temp table columns: {temp_columns}")
                    
                    # Add keyword_score column if missing
                    if 'keyword_score' not in temp_columns:
                        print("🔧 Adding missing keyword_score column to temp table")
                        temp_cursor.execute("ALTER TABLE events ADD COLUMN keyword_score INTEGER DEFAULT 0")
                    else:
                        print("✅ Temp table already has correct schema")
                else:
                    # Create new table
                    print("🔨 Creating new temp table")
                    temp_cursor.execute("""
                        CREATE TABLE events (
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
                            event_type TEXT DEFAULT 'unknown',
                            keyword_score INTEGER DEFAULT 0
                        )
                    """)
                
                # DON'T clear existing events - merge with them instead
                print("🔄 Merging focus week events with existing temp events")
                
                # Count existing events
                temp_cursor.execute("SELECT COUNT(*) FROM events")
                existing_count = temp_cursor.fetchone()[0]
                print(f"📊 Existing temp events: {existing_count}")
                
                # Insert focus week events (with deduplication check)
                inserted_count = 0
                duplicates_skipped = 0
                for event in focus_events:
                    if len(event) == 12:  # Has keyword_score
                        title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type, keyword_score = event
                    else:  # No keyword_score, use default
                        title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type = event
                        keyword_score = 0  # Default value
                    
                    # Check if event already exists in temp (avoid duplicates)
                    temp_cursor.execute("""
                        SELECT id FROM events 
                        WHERE title = ? AND normalized_date = ? AND platform = ?
                    """, (title, normalized_date, platform))
                    
                    if not temp_cursor.fetchone():
                        # Insert with all 12 fields
                        temp_cursor.execute("""
                            INSERT INTO events (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type, keyword_score)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type, keyword_score))
                        
                        inserted_count += 1
                    else:
                        duplicates_skipped += 1
                
                temp_conn.commit()
                
                # Get final count
                temp_cursor.execute("SELECT COUNT(*) FROM events")
                final_count = temp_cursor.fetchone()[0]
                
                print(f"✅ Pulled {inserted_count} focus week events to temp database")
                if duplicates_skipped > 0:
                    print(f"🔄 Skipped {duplicates_skipped} duplicate events")
                print(f"📊 Final temp database: {final_count} total events ({existing_count} existing + {inserted_count} new)")
                
                # Show some examples
                if inserted_count > 0:
                    print(f"\n📋 SAMPLE PULLED EVENTS:")
                    for i, event in enumerate(focus_events[:3]):
                        if len(event) == 12:  # Has keyword_score
                            title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type, keyword_score = event
                        else:  # No keyword_score, use default
                            title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type = event
                            keyword_score = 0  # Default value
                        print(f"  {i+1}. {title[:60]}...")
                        print(f"     📅 {normalized_date} | 🕒 {time} | 📍 {location[:40]}...")
                        print(f"     🏷️ {event_type} | 💰 {price} | ⭐ Score: {keyword_score}")
                
                return True
                
    except Exception as e:
        print(f"❌ Error pulling events from storage: {e}")
        return False

def get_storage_summary():
    """Get summary of events in storage database"""
    
    # Get absolute paths from project root
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    storage_db_path = os.path.join(project_root, "crew_core", "data", "storage_events.db")
    
    if not os.path.exists(storage_db_path):
        print(f"❌ Storage database not found: {storage_db_path}")
        return None
    
    try:
        with sqlite3.connect(storage_db_path) as conn:
            cursor = conn.cursor()
            
            # Get total count
            cursor.execute("SELECT COUNT(*) FROM events")
            total_count = cursor.fetchone()[0]
            
            # Get count by timeframe
            today = datetime.now()
            week_cutoff = today + timedelta(days=7)
            month_cutoff = today + timedelta(days=30)
            
            week_cutoff_str = week_cutoff.strftime('%Y-%m-%d')
            month_cutoff_str = month_cutoff.strftime('%Y-%m-%d')
            
            # Focus week (≤7 days)
            cursor.execute("SELECT COUNT(*) FROM events WHERE normalized_date <= ?", (week_cutoff_str,))
            focus_week_count = cursor.fetchone()[0]
            
            # Visibility week (8-14 days)
            cursor.execute("SELECT COUNT(*) FROM events WHERE normalized_date > ? AND normalized_date <= ?", (week_cutoff_str, month_cutoff_str))
            visibility_week_count = cursor.fetchone()[0]
            
            # Long term (>30 days)
            cursor.execute("SELECT COUNT(*) FROM events WHERE normalized_date > ?", (month_cutoff_str,))
            long_term_count = cursor.fetchone()[0]
            
            return {
                'total': total_count,
                'focus_week': focus_week_count,
                'visibility_week': visibility_week_count,
                'long_term': long_term_count
            }
            
    except Exception as e:
        print(f"❌ Error getting storage summary: {e}")
        return None

if __name__ == "__main__":
    # Test the utility
    print("🧪 TESTING PULL DB UTILITY")
    print("=" * 50)
    
    # Show storage summary
    summary = get_storage_summary()
    if summary:
        print(f"📊 STORAGE SUMMARY:")
        print(f"  Total events: {summary['total']}")
        print(f"  Focus week (≤7 days): {summary['focus_week']}")
        print(f"  Visibility week (8-30 days): {summary['visibility_week']}")
        print(f"  Long term (>30 days): {summary['long_term']}")
    
    # Test pulling focus week events
    print(f"\n🔄 Testing pull from storage...")
    success = pull_focus_week_from_storage()
    
    if success:
        print("✅ Pull utility test successful!")
    else:
        print("❌ Pull utility test failed!")
