#!/usr/bin/env python3
"""
Simple utility to import scraped events JSON into SQLite for analysis
"""

import sqlite3
import json
import os
from datetime import datetime, timedelta
from pathlib import Path

def normalize_date(date_str):
    """Convert relative dates to actual dates"""
    if not date_str or date_str.lower() == 'na':
        return date_str
    
    today = datetime.now()
    
    if date_str.lower() == 'today':
        return today.strftime('%Y-%m-%d')
    elif date_str.lower() == 'tomorrow':
        tomorrow = today + timedelta(days=1)
        return tomorrow.strftime('%Y-%m-%d')
    
    # Handle day names like "Tuesday", "Friday", "Saturday", "Sunday"
    day_names = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
    if date_str.lower() in day_names:
        # Find next occurrence of this day
        target_day = day_names.index(date_str.lower())
        current_day = today.weekday()
        days_ahead = target_day - current_day
        if days_ahead <= 0:  # Target day already happened this week
            days_ahead += 7
        target_date = today + timedelta(days=days_ahead)
        return target_date.strftime('%Y-%m-%d')
    
    # Handle dates like "Wed, Aug 6" - assume current year
    try:
        # Try to parse common Eventbrite date formats
        date_patterns = [
            '%a, %b %d',  # Wed, Aug 6
            '%b %d',      # Aug 6
        ]
        
        for pattern in date_patterns:
            try:
                parsed_date = datetime.strptime(date_str, pattern)
                parsed_date = parsed_date.replace(year=today.year)
                return parsed_date.strftime('%Y-%m-%d')
            except ValueError:
                continue
    except:
        pass
    
    return date_str

def import_events_to_db():
    """Import latest scraping results into a simple SQLite database"""
    
    # Find latest results file
    pattern = "weekly_events_direct_results_*.json"
    files = list(Path(".").glob(pattern))
    
    if not files:
        print("❌ No scraping results files found")
        return
    
    latest_file = max(files, key=lambda f: f.stat().st_mtime)
    print(f"📄 Loading: {latest_file}")
    
    # Load JSON data
    with open(latest_file, 'r') as f:
        data = json.load(f)
    
    # Debug: Check data structure
    print(f"📊 Data type: {type(data)}")
    print(f"📊 Data length: {len(data) if isinstance(data, (list, dict)) else 'N/A'}")
    
    # Handle case where data might be a string or different structure
    if isinstance(data, str):
        print("⚠️ Data is a string, attempting to parse as JSON")
        try:
            data = json.loads(data)
            print(f"📊 Parsed data type: {type(data)}")
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse string as JSON: {e}")
            return
    
    # Ensure data is a list
    if not isinstance(data, list):
        print(f"❌ Expected list but got {type(data)}")
        return
    
    # Create simple database with absolute path
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    db_path = os.path.join(project_root, "crew_core", "data", "temp_events.db")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        
        # Drop existing table to recreate with new schema
        cursor.execute("DROP TABLE IF EXISTS events")
        
        # Simple table for raw events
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
        
        # Insert events
        inserted = 0
        for i, result in enumerate(data):
            print(f"🔍 Processing result {i+1}: {type(result)}")
            
            # Ensure result is a dictionary
            if not isinstance(result, dict):
                print(f"⚠️ Skipping non-dict result {i+1}: {type(result)}")
                continue
            
            if not result.get('success') or not result.get('extracted_content'):
                print(f"⚠️ Skipping result {i+1}: success={result.get('success')}, has_content={bool(result.get('extracted_content'))}")
                continue
            
            try:
                content_data = json.loads(result['extracted_content'])
                
                # Handle both data structures
                event_list = []
                if isinstance(content_data.get('content'), list):
                    # Structure 1: content is directly an array
                    event_list = content_data.get('content', [])
                elif isinstance(content_data.get('content'), dict) and 'events' in content_data['content']:
                    # Structure 2: content.events is an array
                    event_list = content_data['content'].get('events', [])
                else:
                    print(f"⚠️ Unknown content structure in result {i+1}")
                    continue
                
                print(f"📋 Found {len(event_list)} events in result {i+1}")
                
                for event in event_list:
                    original_date = event.get('date', '')
                    normalized_date = normalize_date(original_date)
                    
                    cursor.execute("""
                        INSERT INTO events (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        event.get('title', ''),
                        original_date,
                        normalized_date,
                        event.get('time', ''),
                        event.get('location', ''),
                        event.get('event_url', ''),
                        event.get('price', ''),
                        result.get('platform', 'eventbrite'),
                        result.get('url', ''),
                        json.dumps(event),
                        'unknown'  # Default event_type
                    ))
                    inserted += 1
                    
            except json.JSONDecodeError as e:
                print(f"⚠️ JSON decode error in result {i+1}: {e}")
                continue
            except Exception as e:
                print(f"⚠️ Error processing result {i+1}: {e}")
                continue
        
        conn.commit()
        print(f"💾 Inserted {inserted} events into {db_path}")

if __name__ == "__main__":
    import_events_to_db() 