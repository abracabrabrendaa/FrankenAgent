#!/usr/bin/env python3
"""
Simple deduplication functions for workflow integration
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

def dedupe_temp_events(threshold=0.9):
    """
    Deduplicate events in temp_events.db and against weekly_events.db and storage_events.db
    Returns: (total_removed, final_count)
    """
    
    temp_db_path = "crew_core/data/temp_events.db"
    main_db_path = "DBs/Databases/events/weekly_events.db"
    storage_db_path = "crew_core/data/storage_events.db"
    
    if not os.path.exists(temp_db_path):
        print(f"❌ Temp database not found: {temp_db_path}")
        return 0, 0
    
    total_removed = 0
    
    # Step 1: Dedupe within temp database
    with sqlite3.connect(temp_db_path) as conn:
        cursor = conn.cursor()
        
        # Get all events
        cursor.execute("SELECT id, title, platform FROM events ORDER BY id")
        events = cursor.fetchall()
        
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
                        'similarity': similarity
                    })
                    processed_ids.add(id2)
        
        # Remove duplicates
        for dup in duplicates:
            cursor.execute("DELETE FROM events WHERE id = ?", (dup['remove_id'],))
            total_removed += 1
        
        conn.commit()
    
    # Step 2: Dedupe against main database
    if os.path.exists(main_db_path):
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
                        'temp_title': temp_title,
                        'main_title': main_title,
                        'similarity': max_similarity
                    })
                    processed_temp_ids.add(temp_id)
                    break
        
        # Remove duplicates from temp database
        for dup in duplicates:
            temp_cursor.execute("DELETE FROM events WHERE id = ?", (dup['temp_id'],))
            total_removed += 1
        
        temp_conn.commit()
        temp_conn.close()
        main_conn.close()
    
    # Step 3: Dedupe against storage database (for future reference)
    if os.path.exists(storage_db_path):
        temp_conn = sqlite3.connect(temp_db_path)
        storage_conn = sqlite3.connect(storage_db_path)
        
        temp_cursor = temp_conn.cursor()
        storage_cursor = storage_conn.cursor()
        
        # Get temp events
        temp_cursor.execute("SELECT id, title, platform FROM events ORDER BY id")
        temp_events = temp_cursor.fetchall()
        
        # Get storage database events
        storage_cursor.execute("SELECT id, title, platform FROM events ORDER BY id")
        storage_events = storage_cursor.fetchall()
        
        duplicates = []
        processed_temp_ids = set()
        
        for temp_id, temp_title, temp_platform in temp_events:
            if temp_id in processed_temp_ids:
                continue
                
            for storage_id, storage_title, storage_platform in storage_events:
                similarity = calculate_similarity(temp_title, storage_title)
                
                if similarity >= threshold:
                    duplicates.append({
                        'temp_id': temp_id,
                        'temp_title': temp_title,
                        'storage_title': storage_title,
                        'similarity': similarity
                    })
                    processed_temp_ids.add(temp_id)
                    break
        
        # Remove duplicates from temp database
        for dup in duplicates:
            temp_cursor.execute("DELETE FROM events WHERE id = ?", (dup['temp_id'],))
            total_removed += 1
        
        temp_conn.commit()
        temp_conn.close()
        storage_conn.close()
    
    # Get final count
    with sqlite3.connect(temp_db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM events")
        final_count = cursor.fetchone()[0]
    
    return total_removed, final_count

def get_temp_db_summary():
    """Get summary of temp database"""
    
    db_path = "crew_core/data/temp_events.db"
    
    if not os.path.exists(db_path):
        return None
    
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
        
        return {
            'total_events': total_count,
            'platform_breakdown': dict(platform_counts),
            'upcoming_dates': dict(date_counts[:10])  # Next 10 dates
        }

# Simple workflow integration function
def run_deduplication_pipeline():
    """
    Run the complete deduplication pipeline
    Returns: summary dict
    """
    print("🔄 Running deduplication pipeline...")
    print("📋 Checking against: temp_db, weekly_events.db, storage_events.db")
    
    removed, final_count = dedupe_temp_events()
    
    print(f"✅ Removed {removed} duplicates. Final count: {final_count}")
    
    summary = get_temp_db_summary()
    if summary:
        print(f"📊 Platform breakdown: {summary['platform_breakdown']}")
        print(f"📅 Next 5 dates: {dict(list(summary['upcoming_dates'].items())[:5])}")
    
    return summary

if __name__ == "__main__":
    run_deduplication_pipeline() 