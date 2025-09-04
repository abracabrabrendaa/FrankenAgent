#!/usr/bin/env python3
"""
Database deduplication utility - compares temp DB against all event databases
Uses flexible field mapping to find duplicates regardless of schema differences
"""

import sqlite3
import os
from difflib import SequenceMatcher

def get_database_schema_info(db_path):
    """Get schema information for a database"""
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(events)")
            columns = [col[1] for col in cursor.fetchall()]
            return columns
    except Exception as e:
        return None

def map_fields_intelligently(columns):
    """Map database columns to standard field names"""
    field_mapping = {}
    
    # Title field mapping
    title_fields = ['title', 'event_title', 'name', 'event_name']
    for field in title_fields:
        if field in columns:
            field_mapping['title'] = field
            break
    
    # Date field mapping
    date_fields = ['normalized_date', 'event_date', 'start_date', 'date', 'event_start']
    for field in date_fields:
        if field in columns:
            field_mapping['date'] = field
            break
    
    # Location field mapping
    location_fields = ['location', 'event_location', 'venue', 'address', 'place']
    for field in location_fields:
        if field in columns:
            field_mapping['location'] = field
            break
    
    # Time field mapping
    time_fields = ['time', 'event_time', 'start_time', 'time_start']
    for field in time_fields:
        if field in columns:
            field_mapping['time'] = field
            break
    
    # Platform field mapping
    platform_fields = ['platform', 'platform_name', 'source', 'source_platform']
    for field in platform_fields:
        if field in columns:
            field_mapping['platform'] = field
            break
    
    return field_mapping

def extract_events_with_mapping(db_path, field_mapping):
    """Extract events using the field mapping"""
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            
            # Build SELECT query using available fields
            select_fields = []
            for standard_field, actual_field in field_mapping.items():
                select_fields.append(f"{actual_field} as {standard_field}")
            
            if not select_fields:
                return []
            
            query = f"SELECT {', '.join(select_fields)} FROM events"
            cursor.execute(query)
            events = cursor.fetchall()
            
            # Convert to list of dicts for easier comparison
            field_names = list(field_mapping.keys())
            return [dict(zip(field_names, event)) for event in events]
            
    except Exception as e:
        print(f"  ❌ Error reading {os.path.basename(db_path)}: {e}")
        return []

def calculate_similarity(text1, text2):
    """Calculate text similarity between two strings"""
    if not text1 or not text2:
        return 0.0
    
    # Normalize text for comparison
    text1 = str(text1).lower().strip()
    text2 = str(text2).lower().strip()
    
    if text1 == text2:
        return 1.0
    
    # Use sequence matcher for fuzzy comparison
    return SequenceMatcher(None, text1, text2).ratio()

def find_duplicates_flexibly(temp_events, existing_events, similarity_threshold=0.8):
    """Find duplicates using flexible matching"""
    duplicates = []
    processed_temp_ids = set()
    
    for temp_event in temp_events:
        temp_id = temp_event['id']
        
        if temp_id in processed_temp_ids:
            continue
        
        for existing_event in existing_events:
            # Check for exact matches first
            if (temp_event.get('title') == existing_event.get('title') and
                temp_event.get('date') == existing_event.get('date') and
                temp_event.get('time') == existing_event.get('time') and
                temp_event.get('location') == existing_event.get('location')):
                
                duplicates.append({
                    'temp_id': temp_id,
                    'title': temp_event.get('title'),
                    'reason': 'Exact match in existing database',
                    'existing_event': existing_event
                })
                processed_temp_ids.add(temp_id)
                break
            
            # Check for fuzzy matches on title
            elif (temp_event.get('title') and existing_event.get('title')):
                title_similarity = calculate_similarity(
                    temp_event.get('title'), 
                    existing_event.get('title')
                )
                
                if title_similarity >= similarity_threshold:
                    duplicates.append({
                        'temp_id': temp_id,
                        'title': temp_event.get('title'),
                        'reason': f'High title similarity ({title_similarity:.2f}) with existing event',
                        'existing_event': existing_event
                    })
                    processed_temp_ids.add(temp_id)
                    break
    
    return duplicates

def compare_temp_vs_all_dbs():
    """
    Compare temp_events.db against all event databases
    Remove duplicates using flexible field mapping
    """
    
    # Get absolute paths from project root
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    temp_db_path = os.path.join(project_root, "crew_core", "data", "temp_events.db")
    
    # Target databases to check against
    target_dbs = [
        os.path.join(project_root, "DBs", "Databases", "events", "weekly_events.db"),
        os.path.join(project_root, "DBs", "Databases", "events", "events_conferences.db"), 
        os.path.join(project_root, "DBs", "Databases", "events", "events_investor_innovation.db"),
        os.path.join(project_root, "DBs", "Databases", "events", "events_platforms.db"),
        os.path.join(project_root, "crew_core", "data", "storage_events.db")  # Add storage events to deduplication check
    ]
    
    if not os.path.exists(temp_db_path):
        print(f"❌ Temp database not found: {temp_db_path}")
        return 0, 0
    
    print("🔍 BASIC DEDUPLICATION: Comparing temp DB vs all event databases")
    print("=" * 70)
    
    with sqlite3.connect(temp_db_path) as temp_conn:
        temp_cursor = temp_conn.cursor()
        
        # Get events from temp database
        temp_cursor.execute("""
            SELECT id, title, date, normalized_date, time, location, event_url, platform 
            FROM events 
            ORDER BY id
        """)
        temp_raw_events = temp_cursor.fetchall()
        
        if not temp_raw_events:
            print("📋 No events in temp database to dedupe")
            return 0, 0
        
        # Convert temp events to dict format
        temp_events = []
        for event in temp_raw_events:
            temp_events.append({
                'id': event[0],
                'title': event[1],
                'date': event[2],
                'normalized_date': event[3],
                'time': event[4],
                'location': event[5],
                'event_url': event[6],
                'platform': event[7]
            })
        
        print(f"📊 Temp DB: {len(temp_events)} events")
        
        # Collect all events from all databases using flexible mapping
        all_existing_events = []
        for db_path in target_dbs:
            if not os.path.exists(db_path):
                print(f"  📁 Database not found: {os.path.basename(db_path)}")
                continue
            
            print(f"  🔍 Analyzing {os.path.basename(db_path)}...")
            
            # Get schema info
            columns = get_database_schema_info(db_path)
            if not columns:
                print(f"    ❌ Could not read schema")
                continue
            
            # Map fields intelligently
            field_mapping = map_fields_intelligently(columns)
            if not field_mapping:
                print(f"    ⚠️  No mappable fields found")
                continue
            
            print(f"    📋 Mapped fields: {field_mapping}")
            
            # Extract events using mapping
            events = extract_events_with_mapping(db_path, field_mapping)
            if events:
                all_existing_events.extend(events)
                print(f"    ✅ Loaded {len(events)} events")
            else:
                print(f"    ⚠️  No events loaded")
        
        if not all_existing_events:
            print("📋 No existing events to compare against")
            return 0, 0
        
        print(f"📊 Total existing events: {len(all_existing_events)}")
        
        # Find duplicates using flexible matching
        duplicates = find_duplicates_flexibly(temp_events, all_existing_events)
        
        # Remove duplicates from temp database
        removed_count = 0
        for dup in duplicates:
            temp_cursor.execute("DELETE FROM events WHERE id = ?", (dup['temp_id'],))
            removed_count += 1
            print(f"🗑️  Removed: '{dup['title']}' - {dup['reason']}")
        
        temp_conn.commit()
        
        # Show final count
        temp_cursor.execute("SELECT COUNT(*) FROM events")
        final_count = temp_cursor.fetchone()[0]
        
        print(f"\n✅ Basic deduplication complete!")
        print(f"  Removed: {removed_count} duplicates")
        print(f"  Final temp DB count: {final_count} events")
        
        return removed_count, final_count

def show_deduplication_summary():
    """Show summary after basic deduplication"""
    
    temp_db_path = "crew_core/data/temp_events.db"
    
    if not os.path.exists(temp_db_path):
        print(f"❌ Temp database not found: {temp_db_path}")
        return
    
    with sqlite3.connect(temp_db_path) as conn:
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT title, location, time, normalized_date, platform 
            FROM events 
            ORDER BY normalized_date, time, title
        """)
        events = cursor.fetchall()
        
        print(f"\n📋 REMAINING EVENTS IN TEMP DB ({len(events)}):")
        print("=" * 80)
        
        for i, (title, location, time, date, platform) in enumerate(events, 1):
            print(f"{i:2d}. {title}")
            print(f"    📍 {location or 'No location'}")
            print(f"    🕒 {time or 'No time'} | 📅 {date or 'No date'} | {platform}")
            print()

def run_basic_deduplication():
    """Run the basic deduplication pipeline"""
    
    print("🔍 BASIC DEDUPLICATION PIPELINE")
    print("=" * 50)
    print("Comparing temp DB against all event databases")
    print("Removing exact duplicates before advanced dedupe")
    print("=" * 50)
    
    removed, final_count = compare_temp_vs_all_dbs()
    
    if removed > 0:
        print(f"\n📊 BASIC DEDUPLICATION SUMMARY:")
        show_deduplication_summary()
    
    return removed, final_count

if __name__ == "__main__":
    run_basic_deduplication()
