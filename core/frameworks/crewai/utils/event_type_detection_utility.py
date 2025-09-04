#!/usr/bin/env python3
"""
Simple Event Type Detection Utility
Detects if event is conference, pitch, or networking
"""

import sqlite3
import os

def detect_event_type(title):
    """Simple event type detection based on title keywords"""
    if not title:
        return 'unknown'
    
    title_lower = title.lower()
    
    # Conference keywords
    if any(word in title_lower for word in ['conference', 'summit', 'expo', 'forum', 'symposium']):
        return 'conference'
    
    # Pitch keywords  
    elif any(word in title_lower for word in ['pitch', 'demo', 'competition', 'hackathon', 'showcase']):
        return 'pitch'
    
    # Networking keywords
    elif any(word in title_lower for word in ['networking', 'meetup', 'social', 'drinks', 'mixer', 'happy hour']):
        return 'networking'
    
    # Default to unknown
    else:
        return 'unknown'

def add_event_types_to_db():
    """Add event_type column and populate with detected types"""
    
    # Get absolute paths from project root
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    db_path = os.path.join(project_root, "crew_core", "data", "temp_events.db")
    
    if not os.path.exists(db_path):
        print(f"❌ Temp database not found: {db_path}")
        return False
    
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            
            # Add event_type column if it doesn't exist
            cursor.execute("PRAGMA table_info(events)")
            columns = [column[1] for column in cursor.fetchall()]
            
            if 'event_type' not in columns:
                cursor.execute("ALTER TABLE events ADD COLUMN event_type TEXT DEFAULT 'unknown'")
                print("✅ Added event_type column")
            
            # Get all events and detect types
            cursor.execute("SELECT id, title FROM events")
            events = cursor.fetchall()
            
            print(f"🔍 Detecting types for {len(events)} events...")
            
            type_counts = {'conference': 0, 'pitch': 0, 'networking': 0, 'unknown': 0}
            
            for event_id, title in events:
                event_type = detect_event_type(title)
                type_counts[event_type] += 1
                
                cursor.execute("UPDATE events SET event_type = ? WHERE id = ?", (event_type, event_id))
            
            conn.commit()
            
            # Show results
            print(f"📊 Results: {type_counts['conference']} conferences, {type_counts['pitch']} pitches, {type_counts['networking']} networking, {type_counts['unknown']} unknown")
            
            return True
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    add_event_types_to_db()
