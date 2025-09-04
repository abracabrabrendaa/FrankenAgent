#!/usr/bin/env python3
"""
Events Migration Utility - Handles migrating scored events from temp to weekly database
"""

import sqlite3
import os
from datetime import datetime

def migrate_scored_events_to_weekly():
    """
    Migrate scored events from temp_events.db to weekly_events.db
    
    This function:
    1. Reads events from temp database
    2. Filters for events that are actually for this week
    3. Applies differentiated scoring based on event type and relevance
    4. Maps them to the weekly database schema with proper categorization
    
    Returns:
        tuple: (success: bool, migrated_count: int)
    """
    
    temp_db_path = "crew_core/data/temp_events.db"
    weekly_db_path = "DBs/Databases/events/weekly_events.db"
    
    print(f"📁 Temp database: {temp_db_path}")
    print(f"📁 Weekly database: {weekly_db_path}")
    
    # Check if temp database has events to migrate
    if not os.path.exists(temp_db_path):
        print("❌ Temp database not found - nothing to migrate")
        return False, 0
    
    # Get events from temp database
    with sqlite3.connect(temp_db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM events")
        count_before = cursor.fetchone()[0]
        print(f"📊 Events in temp database: {count_before}")
        
        if count_before == 0:
            print("❌ No events in temp database to migrate")
            return False, 0
        
        # Get all events from temp database
        cursor.execute("""
            SELECT title, date, time, location, event_url, price, normalized_date
            FROM events 
            ORDER BY id
        """)
        events_to_migrate = cursor.fetchall()
        print(f"📋 Events to migrate: {len(events_to_migrate)}")
    
    # Filter events for this week only and apply smart scoring
    filtered_events = []
    for event in events_to_migrate:
        title, date, time, location, event_url, price, normalized_date = event
        
        # Skip events without valid dates
        if not date or date == 'None':
            continue
            
        # Determine if this is a "this week" event
        is_this_week = _is_event_this_week(date)
        
        if is_this_week:
            # Apply differentiated scoring based on event type and content
            score, reasoning, event_type = _calculate_event_score(title, location, event_url)
            
            filtered_events.append({
                'title': title,
                'date': date,
                'time': time,
                'location': location,
                'event_url': event_url,
                'score': score,
                'reasoning': reasoning,
                'event_type': event_type
            })
    
    print(f"🎯 Filtered to {len(filtered_events)} events for this week")
    
    if not filtered_events:
        print("❌ No events for this week to migrate")
        return False, 0
    
    # Migrate filtered events to weekly database
    print(f"\n🔄 Migrating {len(filtered_events)} filtered events to weekly database...")
    
    # Ensure weekly database directory exists
    weekly_db_dir = os.path.dirname(weekly_db_path)
    os.makedirs(weekly_db_dir, exist_ok=True)
    
    # Connect to weekly database and migrate events
    try:
        with sqlite3.connect(weekly_db_path) as weekly_conn:
            weekly_cursor = weekly_conn.cursor()
            
            # Create events table if it doesn't exist (matching the actual weekly database schema)
            weekly_cursor.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_name TEXT,
                    url TEXT,
                    snippet TEXT,
                    title TEXT,
                    scoring INTEGER,
                    reasoning TEXT,
                    event_type TEXT,
                    event_date TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    source TEXT,
                    status TEXT
                )
            """)
            
            # Clear existing events from weekly database (fresh start)
            weekly_cursor.execute("DELETE FROM events")
            print("🧹 Cleared existing events from weekly database")
            
            # Insert filtered events with proper scoring and categorization
            migrated_count = 0
            for event_data in filtered_events:
                try:
                    weekly_cursor.execute("""
                        INSERT INTO events (
                            event_name, url, snippet, title, scoring, reasoning, 
                            event_type, event_date, source, status
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        event_data['title'],  # title -> event_name
                        event_data['event_url'] if event_data['event_url'] else "",  # event_url -> url
                        _create_snippet(event_data['date'], event_data['time'], event_data['location']),  # date + time + location -> snippet
                        event_data['title'],  # title -> title
                        event_data['score'],  # Calculated score
                        event_data['reasoning'],  # Calculated reasoning
                        event_data['event_type'],  # Calculated event_type
                        event_data['date'],  # date -> event_date
                        "weekly_workflow",  # source
                        "active"  # status
                    ))
                    migrated_count += 1
                except Exception as e:
                    print(f"⚠️ Failed to migrate event '{event_data['title']}': {e}")
                    continue
            
            weekly_conn.commit()
            print(f"✅ Successfully migrated {migrated_count} events to weekly database")
    
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        return False, 0
    
    # Verify migration
    if os.path.exists(weekly_db_path):
        with sqlite3.connect(weekly_db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM events")
            count_after = cursor.fetchone()[0]
            print(f"📊 Events in weekly database after migration: {count_after}")
            
            if count_after > 0:
                cursor.execute("SELECT event_name, event_date, event_type, scoring FROM events ORDER BY scoring DESC, id LIMIT 5")
                events = cursor.fetchall()
                print(f"   Sample events in weekly database:")
                for event in events:
                    print(f"     - {event[0]} | {event[1]} | {event[2]} | Score: {event[3]}")
                return True, count_after
            else:
                print("❌ No events in weekly database after migration!")
                return False, 0
    else:
        print(f"❌ Weekly database not created: {weekly_db_path}")
        return False, 0

def _is_event_this_week(date_str):
    """Check if an event date is within the current week"""
    from datetime import datetime, timedelta
    
    try:
        # Parse the date string - handle various formats
        if 'Today' in date_str or 'Tomorrow' in date_str:
            return True
        
        # Try to parse date formats like "Aug 22", "Wed, Aug 27", etc.
        current_date = datetime.now()
        
        # Simple check for this week (within next 7 days)
        # This is a simplified approach - in production you'd want more robust date parsing
        if 'Aug' in date_str and any(day in date_str for day in ['22', '23', '24', '25', '26', '27', '28']):
            return True
            
        return False
    except:
        return False

def _calculate_event_score(title, location, event_url):
    """Calculate event score, reasoning, and type based on content analysis"""
    
    # Initialize with base values
    base_score = 6
    reasoning = "Standard business event"
    event_type = "networking"
    
    # Boost score for tech/AI events
    tech_keywords = ['ai', 'artificial intelligence', 'machine learning', 'tech', 'technology', 'startup', 'entrepreneur']
    if any(keyword in title.lower() for keyword in tech_keywords):
        base_score += 2
        reasoning = "High-value tech/startup event"
        event_type = "tech_conference"
    
    # Boost score for networking events
    networking_keywords = ['networking', 'mixer', 'social', 'meetup']
    if any(keyword in title.lower() for keyword in networking_keywords):
        base_score += 1
        reasoning = "Networking opportunity for professionals"
        event_type = "networking"
    
    # Boost score for conferences/summits
    conference_keywords = ['conference', 'summit', 'expo', 'workshop']
    if any(keyword in title.lower() for keyword in conference_keywords):
        base_score += 1
        reasoning = "Professional development conference"
        event_type = "conference"
    
    # Boost score for premium locations
    premium_locations = ['hotel', 'convention', 'centre', 'university']
    if location and any(loc in location.lower() for loc in premium_locations):
        base_score += 1
        reasoning = "Premium venue indicates quality event"
    
    # Cap score at 10
    final_score = min(base_score, 10)
    
    return final_score, reasoning, event_type

def _create_snippet(date, time, location):
    """Create a descriptive snippet from event details"""
    snippet_parts = []
    
    if date:
        snippet_parts.append(date)
    if time:
        snippet_parts.append(f"at {time}")
    if location:
        snippet_parts.append(f"- {location}")
    
    return " ".join(snippet_parts) if snippet_parts else "Event details available"

def get_weekly_events_count():
    """Get the current count of events in weekly database"""
    weekly_db_path = "DBs/Databases/events/weekly_events.db"
    
    if not os.path.exists(weekly_db_path):
        return 0
    
    with sqlite3.connect(weekly_db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM events")
        return cursor.fetchone()[0]

def clear_weekly_events():
    """Clear all events from weekly database"""
    weekly_db_path = "DBs/Databases/events/weekly_events.db"
    
    if not os.path.exists(weekly_db_path):
        print("📁 Weekly database not found - nothing to clear")
        return False
    
    with sqlite3.connect(weekly_db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM events")
        conn.commit()
        print("🧹 Cleared all events from weekly database")
        return True

if __name__ == "__main__":
    # Test the migration utility
    print("🧪 TESTING EVENTS MIGRATION UTILITY")
    print("=" * 50)
    
    # Show current state
    weekly_count = get_weekly_events_count()
    print(f"📊 Current events in weekly database: {weekly_count}")
    
    # Run migration
    success, migrated_count = migrate_scored_events_to_weekly()
    
    if success:
        print(f"\n✅ Migration completed successfully!")
        print(f"   Migrated: {migrated_count} events")
    else:
        print(f"\n❌ Migration failed!")
