#!/usr/bin/env python3
"""
Fix invalid event detection - use more conservative regex patterns
"""

import sqlite3
import re

def fix_invalid_events():
    """Re-run invalid event detection with conservative patterns"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    # Get all records
    cursor.execute("SELECT id, url, title, snippet FROM events_500")
    records = cursor.fetchall()
    
    print(f"🔍 Re-analyzing {len(records)} events with conservative patterns...")
    
    # Conservative invalid patterns (much less aggressive)
    conservative_invalid_patterns = [
        r'\b(job|career|hiring|position|employment)\b',  # Job-related
        r'\b(press\s+release)\b',  # Press releases only
        r'\.(pdf|doc|ppt)$',  # Document files
        # Removed: article, blog, news, about, contact, homepage
    ]
    
    fixed_count = 0
    
    for record_id, url, title, snippet in records:
        # Combine text for analysis
        full_text = f"{url} {title} {snippet}".lower()
        
        # Check with conservative patterns
        is_invalid = False
        for pattern in conservative_invalid_patterns:
            if re.search(pattern, full_text, re.IGNORECASE):
                is_invalid = True
                break
        
        # Update database
        cursor.execute("""
            UPDATE events_500 
            SET is_valid_event = ?
            WHERE id = ?
        """, (not is_invalid, record_id))
        
        if not is_invalid:
            fixed_count += 1
    
    conn.commit()
    conn.close()
    
    print(f"✅ Fixed invalid event detection. {fixed_count} events now marked as valid")

def show_comparison():
    """Show before/after comparison"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print(f"\n📊 INVALID EVENT COMPARISON:")
    print("="*50)
    
    # Count valid/invalid events
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_valid_event = TRUE")
    valid_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_valid_event = FALSE")
    invalid_count = cursor.fetchone()[0]
    
    print(f"✅ VALID EVENTS: {valid_count}")
    print(f"❌ INVALID EVENTS: {invalid_count}")
    print(f"📊 TOTAL: {valid_count + invalid_count}")
    
    # Show some sample invalid events to verify
    cursor.execute("""
        SELECT id, title, url
        FROM events_500 
        WHERE is_valid_event = FALSE
        LIMIT 5
    """)
    
    print(f"\n🔍 SAMPLE INVALID EVENTS (to verify):")
    for record_id, title, url in cursor.fetchall():
        print(f"  ID {record_id}: {title[:50]}... | URL: {url[:50]}...")
    
    # Show future events count
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_valid_event = TRUE AND is_after_july_22_2025 = TRUE")
    future_valid_count = cursor.fetchone()[0]
    print(f"\n🎯 FUTURE VALID EVENTS: {future_valid_count}")
    
    conn.close()

if __name__ == "__main__":
    print("🚀 Starting conservative invalid event detection...")
    
    # Step 1: Fix invalid event detection
    fix_invalid_events()
    
    # Step 2: Show comparison
    show_comparison()
    
    print("\n✅ Conservative invalid event detection complete!") 