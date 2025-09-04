#!/usr/bin/env python3
"""
Migration utility - moves scored events from temp DB to weekly_events.db and events_conferences.db
Appends new events without overwriting existing ones
"""

import sqlite3
import os


def migrate_scored_events(weekly_db_path=None, conferences_db_path=None):
    """
    Migration utility - moves scored events from temp DB to weekly_events.db and events_conferences.db
    
    Args:
        weekly_db_path: Path to weekly_events.db (defaults to production path)
        conferences_db_path: Path to events_conferences.db (defaults to production path)
    
    Returns:
        bool: True if migration successful, False otherwise
    """
    
    # Get absolute paths from project root
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    # Default paths - use production database locations
    if weekly_db_path is None:
        weekly_db_path = os.path.join(project_root, "DBs", "Databases", "events", "weekly_events.db")
    if conferences_db_path is None:
        conferences_db_path = os.path.join(project_root, "DBs", "Databases", "events", "events_conferences.db")
    
    temp_db_path = os.path.join(project_root, "crew_core", "data", "temp_events.db")
    
    if not os.path.exists(temp_db_path):
        print(f"❌ Temp database not found: {temp_db_path}")
        return False
    
    print("📦 MIGRATING SCORED EVENTS")
    print("=" * 50)
    
    # Get scored events from temp database
    with sqlite3.connect(temp_db_path) as temp_conn:
        temp_cursor = temp_conn.cursor()
        
        # Get all events (they should be scored by now)
        # First check if keyword_score column exists
        temp_cursor.execute("PRAGMA table_info(events)")
        columns = [col[1] for col in temp_cursor.fetchall()]
        
        if 'keyword_score' in columns:
            temp_cursor.execute("""
                SELECT title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type, keyword_score
                FROM events 
                ORDER BY normalized_date, title
            """)
            temp_events = temp_cursor.fetchall()
        else:
            # keyword_score column doesn't exist, use default value
            temp_cursor.execute("""
                SELECT title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type
                FROM events 
                ORDER BY normalized_date, title
            """)
            temp_events = [(event + (0,)) for event in temp_cursor.fetchall()]  # Add default keyword_score
        
        if not temp_events:
            print("📋 No events in temp database to migrate")
            return True
        
        print(f"📊 Found {len(temp_events)} events to migrate")
    
    # Migrate to weekly_events.db
    weekly_migrated = migrate_to_weekly_db(temp_events, weekly_db_path)
    
    # Migrate conference events to events_conferences.db
    conferences_migrated = migrate_to_conferences_db(temp_events, conferences_db_path)
    
    if weekly_migrated and conferences_migrated:
        print("✅ Migration complete!")
        return True
    else:
        print("❌ Migration failed!")
        return False

def migrate_to_weekly_db(events, weekly_db_path):
    """Migrate events to weekly_events.db with schema that matches digest generator expectations"""
    
    print(f"\n📊 Migrating to weekly_events.db...")
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(weekly_db_path), exist_ok=True)
    
    with sqlite3.connect(weekly_db_path) as weekly_conn:
        weekly_cursor = weekly_conn.cursor()
        
        # First, check what schema we actually have
        weekly_cursor.execute("PRAGMA table_info(events)")
        existing_columns = [col[1] for col in weekly_cursor.fetchall()]
        print(f"📋 Existing weekly_events.db columns: {existing_columns}")
        
        # Create table if it doesn't exist - use the existing schema if possible
        if not existing_columns:
            print("🔨 Creating new weekly_events.db table...")
            weekly_cursor.execute("""
                CREATE TABLE events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT,
                    event_date TEXT,
                    snippet TEXT,
                    url TEXT,
                    scoring INTEGER DEFAULT 0,
                    reasoning TEXT,
                    event_type TEXT DEFAULT 'unknown',
                    platform TEXT,
                    time TEXT,
                    price TEXT,
                    raw_data TEXT
                )
            """)
            existing_columns = ['id', 'title', 'event_date', 'snippet', 'url', 'scoring', 'reasoning', 'event_type', 'platform', 'time', 'price', 'raw_data']
        
        # Check if we have the required columns for migration
        required_columns = ['title', 'event_date', 'snippet', 'url']
        missing_columns = [col for col in required_columns if col not in existing_columns]
        
        if missing_columns:
            print(f"⚠️  Missing required columns: {missing_columns}")
            print("🔧 Adding missing columns...")
            for col in missing_columns:
                if col == 'event_date':
                    weekly_cursor.execute("ALTER TABLE events ADD COLUMN event_date TEXT")
                elif col == 'snippet':
                    weekly_cursor.execute("ALTER TABLE events ADD COLUMN snippet TEXT")
                elif col == 'url':
                    weekly_cursor.execute("ALTER TABLE events ADD COLUMN url TEXT")
        
        # Insert events with field mapping to match digest generator expectations
        inserted_count = 0
        for event in events:
            try:
                # Extract event data - handle different event formats
                if len(event) >= 12:  # Full event with all fields
                    title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type, keyword_score = event
                elif len(event) >= 11:  # Event without keyword_score
                    title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type = event
                    keyword_score = 0
                else:
                    print(f"⚠️  Skipping event with insufficient fields: {len(event)} fields")
                    continue
                
                # Check if event already exists (avoid duplicates)
                weekly_cursor.execute("""
                    SELECT id FROM events 
                    WHERE title = ? AND event_date = ?
                """, (title, normalized_date))
                
                if not weekly_cursor.fetchone():
                    # Build the INSERT statement dynamically based on available columns
                    available_columns = []
                    values = []
                    
                    if 'title' in existing_columns:
                        available_columns.append('title')
                        values.append(title)
                    
                    if 'event_date' in existing_columns:
                        available_columns.append('event_date')
                        values.append(normalized_date)
                    
                    if 'snippet' in existing_columns:
                        available_columns.append('snippet')
                        values.append(location)
                    
                    if 'url' in existing_columns:
                        available_columns.append('url')
                        values.append(event_url)
                    
                    if 'scoring' in existing_columns:
                        available_columns.append('scoring')
                        values.append(keyword_score or 0)
                    
                    if 'reasoning' in existing_columns:
                        available_columns.append('reasoning')
                        values.append("")
                    
                    if 'event_type' in existing_columns:
                        available_columns.append('event_type')
                        values.append(event_type)
                    
                    if 'platform' in existing_columns:
                        available_columns.append('platform')
                        values.append(platform)
                    
                    if 'time' in existing_columns:
                        available_columns.append('time')
                        values.append(time)
                    
                    if 'price' in existing_columns:
                        available_columns.append('price')
                        values.append(price)
                    
                    if 'raw_data' in existing_columns:
                        available_columns.append('raw_data')
                        values.append(raw_data)
                    
                    # Execute the INSERT
                    if available_columns:
                        placeholders = ', '.join(['?' for _ in available_columns])
                        columns_str = ', '.join(available_columns)
                        
                        weekly_cursor.execute(f"""
                            INSERT INTO events ({columns_str})
                            VALUES ({placeholders})
                        """, values)
                        
                        inserted_count += 1
                    else:
                        print(f"⚠️  No available columns for event: {title}")
                
            except Exception as e:
                print(f"⚠️  Error processing event: {e}")
                continue
        
        weekly_conn.commit()
        print(f"  ✅ Added {inserted_count} new events to weekly_events.db")
        
        return True

def migrate_to_conferences_db(events, conferences_db_path):
    """Migrate conference-type events to events_conferences.db with simple field mapping"""
    
    print(f"\n📊 Migrating conference events to events_conferences.db...")
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(conferences_db_path), exist_ok=True)
    
    with sqlite3.connect(conferences_db_path) as conf_conn:
        conf_cursor = conf_conn.cursor()
        
        # Create table if it doesn't exist - match the real conferences schema
        conf_cursor.execute("""
            CREATE TABLE IF NOT EXISTS events_conferences (
                id INT,
                url TEXT,
                title TEXT,
                snippet TEXT,
                search_term TEXT,
                position REAL,
                search_index INT,
                domain TEXT,
                duplicate_group_id INT,
                is_platform_page NUM,
                platform_name TEXT,
                is_valid_event NUM,
                has_future_date NUM,
                event_date TEXT,
                event_location TEXT,
                event_type TEXT,
                is_after_july_22_2025 NUM,
                filter_category TEXT,
                is_positive_event NUM,
                marsdd_deduped NUM,
                domain_group TEXT,
                domain_group_id INT,
                singular_domain INT,
                eventbrite_event INT,
                key_sites NUM,
                indices INT
            )
        """)
        
        # Filter for conference-type events (simple keyword detection)
        conference_keywords = ['conference', 'summit', 'symposium', 'convention', 'expo', 'forum']
        conference_events = []
        
        for event in events:
            title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type, keyword_score = event
            
            # Check if title contains conference keywords
            title_lower = title.lower()
            if any(keyword in title_lower for keyword in conference_keywords):
                conference_events.append(event)
        
        print(f"  📋 Found {len(conference_events)} conference-type events")
        
        # Insert conference events (simple field mapping, ignore complex fields)
        inserted_count = 0
        for event in conference_events:
            title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type, keyword_score = event
            
            # Check if event already exists (avoid duplicates)
            conf_cursor.execute("""
                SELECT id FROM events_conferences 
                WHERE title = ? AND event_date = ? AND url = ?
            """, (title, normalized_date, event_url))
            
            if not conf_cursor.fetchone():
                # Insert new conference event - map core fields, leave others blank
                conf_cursor.execute("""
                    INSERT INTO events_conferences (
                        url, title, snippet, event_date, event_location, event_type, platform_name
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (event_url, title, raw_data, normalized_date, location, event_type, platform))
                inserted_count += 1
        
        conf_conn.commit()
        print(f"  ✅ Added {inserted_count} new conference events to events_conferences.db")
        
        return True

def show_migration_summary():
    """Show summary of migrated events"""
    
    weekly_db_path = "DBs/Databases/events/weekly_events.db"
    conferences_db_path = "DBs/Databases/events/events_conferences.db"
    
    print(f"\n📊 MIGRATION SUMMARY:")
    print("=" * 50)
    
    # Weekly events count
    if os.path.exists(weekly_db_path):
        with sqlite3.connect(weekly_db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM events")
            count = cursor.fetchone()[0]
            print(f"weekly_events.db: {count} events")
    
    # Conference events count
    if os.path.exists(conferences_db_path):
        with sqlite3.connect(conferences_db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM events_conferences") # Changed table name
            count = cursor.fetchone()[0]
            print(f"events_conferences.db: {count} events")

def run_migration():
    """Run the complete migration pipeline"""
    
    print("📦 EVENT MIGRATION PIPELINE")
    print("=" * 50)
    print("Migrating scored events from temp DB to:")
    print("  • weekly_events.db (all events)")
    print("  • events_conferences.db (conference events)")
    print("=" * 50)
    
    success = migrate_scored_events()
    
    if success:
        show_migration_summary()
    
    return success

if __name__ == "__main__":
    run_migration()
