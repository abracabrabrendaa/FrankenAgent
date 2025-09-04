#!/usr/bin/env python3
"""
Add Lu.ma test results to temp_events.db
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
    
    # Handle dates like "Jul 25", "Jul 26", etc.
    try:
        # Try to parse Lu.ma date format (Jul 25)
        parsed_date = datetime.strptime(date_str, '%b %d')
        parsed_date = parsed_date.replace(year=today.year)
        
        # If the date has already passed this year, assume next year
        if parsed_date < today:
            parsed_date = parsed_date.replace(year=today.year + 1)
        
        return parsed_date.strftime('%Y-%m-%d')
    except ValueError:
        pass
    
    return date_str

def add_luma_events_to_db():
    """Add Lu.ma test results to temp_events.db"""
    
    # Load Lu.ma test results
    luma_file = "luma_test_results_1753310478.json"
    
    if not os.path.exists(luma_file):
        print(f"❌ Lu.ma results file not found: {luma_file}")
        return
    
    print(f"📄 Loading: {luma_file}")
    
    # Load JSON data
    with open(luma_file, 'r') as f:
        data = json.load(f)
    
    if not data.get('success') or not data.get('extracted_content'):
        print("❌ Invalid Lu.ma results data")
        return
    
    # Parse extracted content
    try:
        content_data = json.loads(data['extracted_content'])
        event_list = content_data.get('content', [])
    except json.JSONDecodeError:
        print("❌ Failed to parse extracted content")
        return
    
    # Connect to temp database
    db_path = "crew_core/data/temp_events.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Temp database not found: {db_path}")
        return
    
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        
        # Insert Lu.ma events
        inserted = 0
        for event in event_list:
            original_date = event.get('date', '')
            normalized_date = normalize_date(original_date)
            
            cursor.execute("""
                INSERT INTO events (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                event.get('title', ''),
                original_date,
                normalized_date,
                event.get('time', ''),
                event.get('location', ''),
                event.get('event_url', ''),
                event.get('price', ''),
                'luma',
                data.get('test_url', ''),
                json.dumps(event)
            ))
            inserted += 1
        
        conn.commit()
        print(f"💾 Inserted {inserted} Lu.ma events into {db_path}")
        
        # Show total count
        cursor.execute("SELECT COUNT(*) FROM events")
        total_count = cursor.fetchone()[0]
        print(f"📊 Total events in temp database: {total_count}")

if __name__ == "__main__":
    add_luma_events_to_db() 