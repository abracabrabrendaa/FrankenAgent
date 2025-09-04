#!/usr/bin/env python3
"""
Simple regex deduplication utility for events
"""

import sqlite3
import re
import json
from difflib import SequenceMatcher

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

def dedupe_within_temp_db(threshold=0.9):
    """Deduplicate events within temp_events.db"""
    
    db_path = "crew_core/data/temp_events.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Temp database not found: {db_path}")
        return
    
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        
        # Get all events
        cursor.execute("SELECT id, title, platform FROM events ORDER BY id")
        events = cursor.fetchall()
        
        print(f"🔍 Analyzing {len(events)} events for duplicates...")
        
        duplicates = []
        processed_ids = set()
        
        for i, (id1, title1, platform1) in enumerate(events):
            if id1 in processed_ids:
                continue
                
            for j, (id2, title2, platform2) in enumerate(events[i+1:], i+1):
                if id2 in processed_ids:
                    continue
                
                similarity = calculate_similarity(title1, title2)
                
                if similarity >= threshold:
                    duplicates.append({
                        'keep_id': id1,
                        'remove_id': id2,
                        'title1': title1,
                        'title2': title2,
                        'platform1': platform1,
                        'platform2': platform2,
                        'similarity': similarity
                    })
                    processed_ids.add(id2)
        
        # Remove duplicates
        removed_count = 0
        for dup in duplicates:
            cursor.execute("DELETE FROM events WHERE id = ?", (dup['remove_id'],))
            removed_count += 1
            print(f"🗑️  Removed duplicate: '{dup['title2']}' (similarity: {dup['similarity']:.2f})")
        
        conn.commit()
        
        # Show final count
        cursor.execute("SELECT COUNT(*) FROM events")
        final_count = cursor.fetchone()[0]
        print(f"✅ Removed {removed_count} duplicates. Final count: {final_count}")
        
        return removed_count

def dedupe_against_main_db(threshold=0.9):
    """Deduplicate temp events against weekly_events.db"""
    
    temp_db_path = "crew_core/data/temp_events.db"
    main_db_path = "DBs/Databases/events/weekly_events.db"
    
    if not os.path.exists(temp_db_path):
        print(f"❌ Temp database not found: {temp_db_path}")
        return
    
    if not os.path.exists(main_db_path):
        print(f"❌ Main database not found: {main_db_path}")
        return
    
    # Connect to both databases
    temp_conn = sqlite3.connect(temp_db_path)
    main_conn = sqlite3.connect(main_db_path)
    
    temp_cursor = temp_conn.cursor()
    main_cursor = main_conn.cursor()
    
    # Get temp events
    temp_cursor.execute("SELECT id, title, platform FROM events ORDER BY id")
    temp_events = temp_cursor.fetchall()
    
    # Get main database events
    main_cursor.execute("SELECT id, title, event_name, source FROM events ORDER BY id")
    main_events = main_cursor.fetchall()
    
    print(f"🔍 Comparing {len(temp_events)} temp events against {len(main_events)} main events...")
    
    duplicates = []
    processed_temp_ids = set()
    
    for temp_id, temp_title, temp_platform in temp_events:
        if temp_id in processed_temp_ids:
            continue
            
        for main_id, main_title, main_event_name, main_source in main_events:
            # Compare against both title and event_name
            similarity_title = calculate_similarity(temp_title, main_title)
            similarity_name = calculate_similarity(temp_title, main_event_name) if main_event_name else 0
            
            max_similarity = max(similarity_title, similarity_name)
            
            if max_similarity >= threshold:
                duplicates.append({
                    'temp_id': temp_id,
                    'main_id': main_id,
                    'temp_title': temp_title,
                    'main_title': main_title,
                    'main_event_name': main_event_name,
                    'temp_platform': temp_platform,
                    'main_source': main_source,
                    'similarity': max_similarity
                })
                processed_temp_ids.add(temp_id)
                break
    
    # Remove duplicates from temp database
    removed_count = 0
    for dup in duplicates:
        temp_cursor.execute("DELETE FROM events WHERE id = ?", (dup['temp_id'],))
        removed_count += 1
        print(f"🗑️  Removed duplicate: '{dup['temp_title']}' matches '{dup['main_title']}' (similarity: {dup['similarity']:.2f})")
    
    temp_conn.commit()
    
    # Show final count
    temp_cursor.execute("SELECT COUNT(*) FROM events")
    final_count = temp_cursor.fetchone()[0]
    print(f"✅ Removed {removed_count} duplicates against main DB. Final temp count: {final_count}")
    
    temp_conn.close()
    main_conn.close()
    
    return removed_count

def show_temp_db_summary():
    """Show summary of temp database"""
    
    db_path = "crew_core/data/temp_events.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Temp database not found: {db_path}")
        return
    
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        
        # Total count
        cursor.execute("SELECT COUNT(*) FROM events")
        total_count = cursor.fetchone()[0]
        
        # Platform breakdown
        cursor.execute("SELECT platform, COUNT(*) FROM events GROUP BY platform")
        platform_counts = cursor.fetchall()
        
        # Date breakdown
        cursor.execute("SELECT normalized_date, COUNT(*) FROM events WHERE normalized_date != '' GROUP BY normalized_date ORDER BY normalized_date")
        date_counts = cursor.fetchall()
        
        print(f"📊 TEMP DATABASE SUMMARY")
        print(f"Total events: {total_count}")
        print(f"\nPlatform breakdown:")
        for platform, count in platform_counts:
            print(f"  {platform}: {count}")
        
        print(f"\nUpcoming dates:")
        for date, count in date_counts[:10]:  # Show next 10 dates
            print(f"  {date}: {count} events")

if __name__ == "__main__":
    import os
    
    print("🔄 STEP 1: Deduplicating within temp database...")
    dedupe_within_temp_db()
    
    print("\n🔄 STEP 2: Deduplicating against main database...")
    dedupe_against_main_db()
    
    print("\n📊 FINAL SUMMARY:")
    show_temp_db_summary() 