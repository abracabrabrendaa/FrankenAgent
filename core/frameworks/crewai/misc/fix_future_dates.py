#!/usr/bin/env python3
"""
Fix future date detection - add precise date parsing for events after July 22nd, 2025
"""

import sqlite3
import re
from datetime import datetime
from typing import Optional

def add_precise_future_column():
    """Add column for precise future date detection"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            ALTER TABLE events_500 
            ADD COLUMN is_after_july_22_2025 BOOLEAN
        """)
        print("✅ Added is_after_july_22_2025 column")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("ℹ️  Column is_after_july_22_2025 already exists")
        else:
            raise e
    
    conn.commit()
    conn.close()

def parse_date_from_text(text: str) -> Optional[datetime]:
    """Parse date from text and return datetime object"""
    
    text = text.lower()
    
    # Pattern 1: "Jul 23, 2025" or "July 23, 2025"
    pattern1 = r'\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2},?\s+2025\b'
    match = re.search(pattern1, text)
    if match:
        date_str = match.group(0)
        try:
            # Clean up the date string
            date_str = date_str.replace(',', '')
            # Map month abbreviations to numbers
            month_map = {
                'jan': '01', 'feb': '02', 'mar': '03', 'apr': '04',
                'may': '05', 'jun': '06', 'jul': '07', 'aug': '08',
                'sep': '09', 'oct': '10', 'nov': '11', 'dec': '12'
            }
            
            parts = date_str.split()
            month_abbr = parts[0][:3]
            day = parts[1].zfill(2)
            year = parts[2]
            
            month = month_map.get(month_abbr, '01')
            date_str_clean = f"{year}-{month}-{day}"
            
            return datetime.strptime(date_str_clean, "%Y-%m-%d")
        except:
            pass
    
    # Pattern 2: "2025-07-23" or "2025/07/23"
    pattern2 = r'\b2025[-/]\d{1,2}[-/]\d{1,2}\b'
    match = re.search(pattern2, text)
    if match:
        date_str = match.group(0)
        try:
            date_str = date_str.replace('/', '-')
            return datetime.strptime(date_str, "%Y-%m-%d")
        except:
            pass
    
    # Pattern 3: "07/23/2025" or "7/23/2025"
    pattern3 = r'\b\d{1,2}/\d{1,2}/2025\b'
    match = re.search(pattern3, text)
    if match:
        date_str = match.group(0)
        try:
            return datetime.strptime(date_str, "%m/%d/%Y")
        except:
            pass
    
    return None

def update_precise_future_dates():
    """Update the precise future date column"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    # Get all records with 2025 dates
    cursor.execute("SELECT id, url, title, snippet FROM events_500 WHERE has_future_date = TRUE")
    records = cursor.fetchall()
    
    print(f"🔍 Analyzing {len(records)} events with 2025 dates...")
    
    july_22_2025 = datetime(2025, 7, 22)
    precise_future_count = 0
    
    for record_id, url, title, snippet in records:
        # Combine text for analysis
        full_text = f"{url} {title} {snippet}"
        
        # Parse date
        event_date = parse_date_from_text(full_text)
        
        # Check if it's after July 22nd, 2025
        is_after_july_22 = False
        if event_date:
            is_after_july_22 = event_date > july_22_2025
            if is_after_july_22:
                precise_future_count += 1
        
        # Update database
        cursor.execute("""
            UPDATE events_500 
            SET is_after_july_22_2025 = ?
            WHERE id = ?
        """, (is_after_july_22, record_id))
    
    conn.commit()
    conn.close()
    
    print(f"✅ Updated precise future dates. Found {precise_future_count} events after July 22nd, 2025")

def show_comparison():
    """Show comparison between old and new future date detection"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print(f"\n📊 FUTURE DATE COMPARISON:")
    print("="*50)
    
    # Old method (has_future_date)
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE has_future_date = TRUE")
    old_future_count = cursor.fetchone()[0]
    
    # New method (is_after_july_22_2025)
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_after_july_22_2025 = TRUE")
    new_future_count = cursor.fetchone()[0]
    
    print(f"🔍 OLD METHOD (has_future_date): {old_future_count} events")
    print(f"🎯 NEW METHOD (after July 22nd, 2025): {new_future_count} events")
    print(f"📉 DIFFERENCE: {old_future_count - new_future_count} events filtered out")
    
    # Show sample precise future events
    cursor.execute("""
        SELECT id, title, event_date
        FROM events_500 
        WHERE is_after_july_22_2025 = TRUE
        LIMIT 5
    """)
    
    print(f"\n🔍 SAMPLE PRECISE FUTURE EVENTS:")
    for record_id, title, event_date in cursor.fetchall():
        print(f"  ID {record_id}: {title[:50]}... | Date: {event_date}")
    
    conn.close()

if __name__ == "__main__":
    print("🚀 Starting precise future date detection...")
    
    # Step 1: Add new column
    add_precise_future_column()
    
    # Step 2: Update precise future dates
    update_precise_future_dates()
    
    # Step 3: Show comparison
    show_comparison()
    
    print("\n✅ Precise future date detection complete!") 