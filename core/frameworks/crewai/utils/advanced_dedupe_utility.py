#!/usr/bin/env python3
"""
Advanced deduplication utility - checks for location/time duplicates
"""

import sqlite3
import re
from difflib import SequenceMatcher
import os

def clean_title_for_comparison(title):
    """Clean title for better regex matching"""
    if not title:
        return ""
    
    # Convert to lowercase
    title = title.lower()
    
    # Remove common prefixes/suffixes
    title = re.sub(r'^(the\s+|a\s+|an\s+)', '', title)
    title = re.sub(r'(\s+event|\s+meetup|\s+conference|\s+summit|\s+workshop|\s+seminar)$', '', title)
    
    # Remove special characters and extra spaces
    title = re.sub(r'[^\w\s]', ' ', title)
    title = re.sub(r'\s+', ' ', title).strip()
    
    return title

def calculate_similarity(str1, str2):
    """Calculate similarity between two strings (0-1)"""
    if not str1 or not str2:
        return 0.0
    
    clean1 = clean_title_for_comparison(str1)
    clean2 = clean_title_for_comparison(str2)
    
    if not clean1 or not clean2:
        return 0.0
    
    return SequenceMatcher(None, clean1, clean2).ratio()

def clean_location(location):
    """Clean location for comparison - be more specific, avoid major cities"""
    if not location:
        return ""
    
    # Convert to lowercase
    location = location.lower()
    
    # Remove major city names and regions (too broad for deduplication)
    location = re.sub(r'(\s+toronto|\s+ontario|\s+canada|\s+markham|\s+richmond\s+hill|\s+mississauga|\s+scarborough|\s+etobicoke|\s+north\s+york|\s+york\s+region|\s+peel\s+region)$', '', location)
    
    # Remove special characters and extra spaces
    location = re.sub(r'[^\w\s]', ' ', location)
    location = re.sub(r'\s+', ' ', location).strip()
    
    # If location is empty after cleaning (was just a city name), return empty
    if len(location) < 3:  # Too short to be meaningful
        return ""
    
    return location

def is_location_similar(loc1, loc2, threshold=0.8):
    """Check if two locations are similar - more strict matching"""
    if not loc1 or not loc2:
        return False
    
    clean1 = clean_location(loc1)
    clean2 = clean_location(loc2)
    
    # If either location is empty after cleaning, don't match
    if not clean1 or not clean2:
        return False
    
    # Exact match after cleaning
    if clean1 == clean2:
        return True
    
    # Similarity check - but only if both locations have meaningful content
    if len(clean1) >= 5 and len(clean2) >= 5:  # Both must have substantial content
        similarity = SequenceMatcher(None, clean1, clean2).ratio()
        return similarity >= threshold
    
    return False

def advanced_dedupe_temp_events():
    """
    Advanced deduplication that checks for:
    1. Same location + same time
    2. Same location + same date  
    3. Similar title + same location
    """
    
    temp_db_path = "crew_core/data/temp_events.db"
    
    if not os.path.exists(temp_db_path):
        print(f"❌ Temp database not found: {temp_db_path}")
        return 0, 0
    
    with sqlite3.connect(temp_db_path) as conn:
        cursor = conn.cursor()
        
        # Get all events with all relevant fields
        cursor.execute("""
            SELECT id, title, date, normalized_date, time, location, platform 
            FROM events 
            ORDER BY id
        """)
        events = cursor.fetchall()
        
        print(f"🔍 Advanced deduplication: Analyzing {len(events)} events...")
        
        duplicates = []
        processed_ids = set()
        
        for i, (id1, title1, date1, norm_date1, time1, location1, platform1) in enumerate(events):
            if id1 in processed_ids:
                continue
                
            for j, (id2, title2, date2, norm_date2, time2, location2, platform2) in enumerate(events[i+1:], i+1):
                if id2 in processed_ids:
                    continue
                
                duplicate_reason = None
                
                # Rule 1: Same location + same time
                if (location1 and location2 and 
                    is_location_similar(location1, location2) and 
                    time1 and time2 and time1 == time2):
                    duplicate_reason = f"Same location + time: {location1} at {time1}"
                
                # Rule 2: Same location + same date (only if location is specific, not just city)
                elif (location1 and location2 and 
                      is_location_similar(location1, location2) and 
                      norm_date1 and norm_date2 and norm_date1 == norm_date2 and
                      len(clean_location(location1)) >= 5):  # Must have specific location
                    duplicate_reason = f"Same location + date: {location1} on {norm_date1}"
                
                # Rule 3: Similar title + same location
                elif (location1 and location2 and 
                      is_location_similar(location1, location2) and 
                      title1 and title2):
                    title_similarity = calculate_similarity(title1, title2)
                    if title_similarity >= 0.7:
                        duplicate_reason = f"Similar title + location: {title_similarity:.2f} similarity"
                
                # Rule 4: High title similarity (original rule)
                elif title1 and title2:
                    title_similarity = calculate_similarity(title1, title2)
                    if title_similarity >= 0.9:
                        duplicate_reason = f"High title similarity: {title_similarity:.2f}"
                
                if duplicate_reason:
                    duplicates.append({
                        'keep_id': id1,
                        'remove_id': id2,
                        'title1': title1,
                        'title2': title2,
                        'location1': location1,
                        'location2': location2,
                        'time1': time1,
                        'time2': time2,
                        'date1': norm_date1,
                        'date2': norm_date2,
                        'reason': duplicate_reason
                    })
                    processed_ids.add(id2)
        
        # Remove duplicates
        removed_count = 0
        for dup in duplicates:
            cursor.execute("DELETE FROM events WHERE id = ?", (dup['remove_id'],))
            removed_count += 1
            print(f"🗑️  Removed: '{dup['title2']}' - {dup['reason']}")
        
        conn.commit()
        
        # Show final count
        cursor.execute("SELECT COUNT(*) FROM events")
        final_count = cursor.fetchone()[0]
        
        print(f"✅ Advanced deduplication complete!")
        print(f"  Removed: {removed_count} duplicates")
        print(f"  Final count: {final_count} events")
        
        return removed_count, final_count

def show_deduplication_summary():
    """Show summary after deduplication"""
    
    temp_db_path = "crew_core/data/temp_events.db"
    
    if not os.path.exists(temp_db_path):
        print(f"❌ Temp database not found: {temp_db_path}")
        return
    
    with sqlite3.connect(temp_db_path) as conn:
        cursor = conn.cursor()
        
        # Get events with location/time info
        cursor.execute("""
            SELECT title, location, time, normalized_date, platform 
            FROM events 
            ORDER BY normalized_date, time, title
        """)
        events = cursor.fetchall()
        
        print(f"\n📋 REMAINING EVENTS ({len(events)}):")
        print("=" * 80)
        
        for i, (title, location, time, date, platform) in enumerate(events, 1):
            print(f"{i:2d}. {title}")
            print(f"    📍 {location or 'No location'}")
            print(f"    🕒 {time or 'No time'} | 📅 {date or 'No date'} | {platform}")
            print()

def run_advanced_deduplication():
    """
    Run advanced deduplication pipeline
    Removes similar events based on location, time, and title similarity
    """
    
    # Get absolute paths from project root
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    temp_db_path = os.path.join(project_root, "crew_core", "data", "temp_events.db")
    
    print("🔍 ADVANCED DEDUPLICATION PIPELINE")
    print("=" * 50)
    print("Checking for:")
    print("  • Same location + same time")
    print("  • Same location + same date")
    print("  • Similar title + same location")
    print("  • High title similarity")
    print("=" * 50)
    
    removed, final_count = advanced_dedupe_temp_events()
    
    if removed > 0:
        print(f"\n📊 DEDUPLICATION SUMMARY:")
        show_deduplication_summary()
    
    return removed, final_count

if __name__ == "__main__":
    run_advanced_deduplication() 