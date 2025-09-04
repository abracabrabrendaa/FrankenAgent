#!/usr/bin/env python3
"""
Positive event detection - use specific patterns to identify actual events
"""

import sqlite3
import re

def add_positive_event_column():
    """Add column for positive event detection"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            ALTER TABLE events_500 
            ADD COLUMN is_positive_event BOOLEAN
        """)
        print("✅ Added is_positive_event column")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("ℹ️  Column is_positive_event already exists")
        else:
            raise e
    
    conn.commit()
    conn.close()

def detect_positive_events():
    """Detect events using positive patterns"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    # Get all records
    cursor.execute("SELECT id, url, title, snippet FROM events_500")
    records = cursor.fetchall()
    
    print(f"🔍 Detecting positive events in {len(records)} records...")
    
    # Positive event patterns
    positive_patterns = [
        r'\b(event|events)\b',
        r'\b(competition|competitions)\b',
        r'\b(pitch|pitching)\b',
        r'\b(conference|conferences)\b',
        r'\b(day|days)\b',
        r'\b(meet|meeting|meetup|meetups)\b',
        r'\b(summit|summits)\b',
        r'\b(workshop|workshops)\b',
        r'\b(hackathon|hackathons)\b',
        r'\b(networking|networks)\b',
        r'\b(symposium|symposiums)\b',
        r'\b(convention|conventions)\b',
        r'\b(festival|festivals)\b',
        r'\b(expo|expos)\b',
        r'\b(showcase|showcases)\b',
        r'\b(demo|demos|demonstration)\b',
        r'\b(launch|launches)\b',
        r'\b(ceremony|ceremonies)\b',
        r'\b(award|awards)\b',
        r'\b(celebration|celebrations)\b'
    ]
    
    positive_count = 0
    
    for record_id, url, title, snippet in records:
        # Combine text for analysis
        full_text = f"{url} {title} {snippet}".lower()
        
        # Check for positive patterns
        is_positive_event = False
        for pattern in positive_patterns:
            if re.search(pattern, full_text, re.IGNORECASE):
                is_positive_event = True
                break
        
        # Update database
        cursor.execute("""
            UPDATE events_500 
            SET is_positive_event = ?
            WHERE id = ?
        """, (is_positive_event, record_id))
        
        if is_positive_event:
            positive_count += 1
    
    conn.commit()
    conn.close()
    
    print(f"✅ Positive event detection complete! Found {positive_count} positive events")

def show_positive_analysis():
    """Show analysis of positive event detection"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print(f"\n📊 POSITIVE EVENT ANALYSIS")
    print("="*50)
    
    # Count positive events
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_positive_event = TRUE")
    positive_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_positive_event = FALSE")
    negative_count = cursor.fetchone()[0]
    
    print(f"  Positive events: {positive_count}")
    print(f"  Negative events: {negative_count}")
    print(f"  Total: {positive_count + negative_count}")
    
    # Compare with previous validity
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_valid_event = TRUE AND is_positive_event = TRUE")
    both_valid = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_valid_event = TRUE AND is_positive_event = FALSE")
    valid_not_positive = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_valid_event = FALSE AND is_positive_event = TRUE")
    positive_not_valid = cursor.fetchone()[0]
    
    print(f"\n🔍 COMPARISON WITH PREVIOUS VALIDITY:")
    print(f"  Both valid AND positive: {both_valid}")
    print(f"  Valid but NOT positive: {valid_not_positive}")
    print(f"  Positive but NOT valid: {positive_not_valid}")
    
    # Filter category breakdown
    cursor.execute("SELECT filter_category, COUNT(*) FROM events_500 WHERE is_positive_event = TRUE GROUP BY filter_category ORDER BY COUNT(*) DESC")
    categories = cursor.fetchall()
    
    print(f"\n🌐 POSITIVE EVENTS BY FILTER CATEGORY:")
    for category, count in categories:
        print(f"  {category}: {count}")
    
    # Future events breakdown
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_positive_event = TRUE AND is_after_july_22_2025 = TRUE")
    future_positive = cursor.fetchone()[0]
    print(f"\n📅 POSITIVE FUTURE EVENTS: {future_positive}")
    
    # Sample positive events
    cursor.execute("""
        SELECT id, title, event_type, is_after_july_22_2025, filter_category
        FROM events_500 
        WHERE is_positive_event = TRUE
        ORDER BY is_after_july_22_2025 DESC
        LIMIT 10
    """)
    
    print(f"\n🔍 SAMPLE POSITIVE EVENTS:")
    for record_id, title, event_type, after_july_22, filter_cat in cursor.fetchall():
        future_mark = " 🚀" if after_july_22 else ""
        print(f"  ID {record_id}: {title[:50]}... | Type: {event_type} | Category: {filter_cat}{future_mark}")
    
    # Sample negative events (to see what we're missing)
    cursor.execute("""
        SELECT id, title, event_type, filter_category
        FROM events_500 
        WHERE is_positive_event = FALSE
        AND filter_category = 'keeper'
        LIMIT 5
    """)
    
    print(f"\n❌ SAMPLE NEGATIVE EVENTS (keepers we might miss):")
    for record_id, title, event_type, filter_cat in cursor.fetchall():
        print(f"  ID {record_id}: {title[:50]}... | Type: {event_type} | Category: {filter_cat}")
    
    conn.close()

if __name__ == "__main__":
    print("🚀 Starting positive event detection...")
    
    # Step 1: Add column
    add_positive_event_column()
    
    # Step 2: Detect positive events
    detect_positive_events()
    
    # Step 3: Show analysis
    show_positive_analysis()
    
    print("\n✅ Positive event detection complete!") 