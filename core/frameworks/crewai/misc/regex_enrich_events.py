#!/usr/bin/env python3
"""
Regex-only event enrichment - fast filtering with regex patterns
Can be easily rolled back if results aren't satisfactory
"""

import sqlite3
import re
from typing import Dict, Any

def add_enrichment_columns():
    """Add critical enrichment columns to events_500 table"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    columns = [
        ('is_platform_page', 'BOOLEAN'),
        ('platform_name', 'TEXT'),
        ('is_valid_event', 'BOOLEAN'),
        ('has_future_date', 'BOOLEAN'),
        ('event_date', 'TEXT'),
        ('event_location', 'TEXT'),
        ('event_type', 'TEXT')
    ]
    
    for column_name, column_type in columns:
        try:
            cursor.execute(f"""
                ALTER TABLE events_500 
                ADD COLUMN {column_name} {column_type}
            """)
            print(f"✅ Added column: {column_name}")
        except sqlite3.OperationalError as e:
            if "duplicate column name" in str(e):
                print(f"ℹ️  Column {column_name} already exists")
            else:
                raise e
    
    conn.commit()
    conn.close()
    print("✅ All enrichment columns added")

def analyze_event_with_regex(url: str, title: str, snippet: str) -> Dict[str, Any]:
    """Analyze event using regex patterns only"""
    
    # Combine all text for analysis
    full_text = f"{url} {title} {snippet}".lower()
    
    # 1. Platform Detection
    is_platform_page = False
    platform_name = None
    
    platform_patterns = {
        'eventbrite': {
            'platform_page': r'eventbrite\.com/(?!e/)',
            'actual_event': r'eventbrite\.com/e/'
        },
        'meetup': {
            'platform_page': r'meetup\.com/(?!.*/events/\d+)',
            'actual_event': r'meetup\.com/.*/events/\d+'
        },
        'linkedin': {
            'platform_page': r'linkedin\.com/events/(?!.*/\d+)',
            'actual_event': r'linkedin\.com/events/.*/\d+'
        }
    }
    
    for platform, patterns in platform_patterns.items():
        if re.search(patterns['platform_page'], url, re.IGNORECASE):
            is_platform_page = True
            platform_name = platform
            break
        elif re.search(patterns['actual_event'], url, re.IGNORECASE):
            platform_name = platform
            break
    
    # 2. Future Date Detection
    has_future_date = False
    event_date = None
    
    future_date_patterns = [
        r'\b(2025|2026)\b',
        r'\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+\d{1,2},?\s+(2025|2026)\b',
        r'\b\d{1,2}/\d{1,2}/(2025|2026)\b',
        r'\b(2025|2026)-\d{2}-\d{2}\b'
    ]
    
    for pattern in future_date_patterns:
        match = re.search(pattern, full_text, re.IGNORECASE)
        if match:
            has_future_date = True
            event_date = match.group(0)
            break
    
    # 3. Event Type Detection
    event_type = None
    
    event_type_patterns = {
        'networking': r'\b(networking|meetup|mixer|social)\b',
        'conference': r'\b(conference|summit|convention|symposium)\b',
        'pitch': r'\b(pitch|pitch\s+competition|startup\s+pitch)\b',
        'workshop': r'\b(workshop|training|bootcamp|masterclass)\b',
        'hackathon': r'\b(hackathon|hack\s+day|code\s+jam)\b'
    }
    
    for event_type_name, pattern in event_type_patterns.items():
        if re.search(pattern, full_text, re.IGNORECASE):
            event_type = event_type_name
            break
    
    # 4. Location Detection
    event_location = None
    
    location_patterns = {
        'virtual': r'\b(virtual|online|zoom|webinar|remote)\b',
        'in_person': r'\b(in\s+person|onsite|physical|downtown|uptown)\b',
        'hybrid': r'\b(hybrid|both|in-person\s+and\s+virtual)\b'
    }
    
    for location_type, pattern in location_patterns.items():
        if re.search(pattern, full_text, re.IGNORECASE):
            event_location = location_type
            break
    
    # 5. Valid Event Detection
    is_valid_event = True
    
    invalid_patterns = [
        r'\b(job|career|hiring|position|employment)\b',
        r'\b(article|blog|news|press\s+release)\b',
        r'\b(about|contact|homepage|main\s+page)\b',
        r'\.(pdf|doc|ppt)$'
    ]
    
    for pattern in invalid_patterns:
        if re.search(pattern, full_text, re.IGNORECASE):
            is_valid_event = False
            break
    
    return {
        'is_platform_page': is_platform_page,
        'platform_name': platform_name,
        'is_valid_event': is_valid_event,
        'has_future_date': has_future_date,
        'event_date': event_date,
        'event_location': event_location,
        'event_type': event_type
    }

def enrich_all_events():
    """Enrich all events using regex patterns"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    # Get all records
    cursor.execute("SELECT id, url, title, snippet FROM events_500")
    records = cursor.fetchall()
    
    print(f"🚀 Starting regex enrichment of {len(records)} events...")
    
    for i, (record_id, url, title, snippet) in enumerate(records, 1):
        if i % 50 == 0:
            print(f"  Processing record {i}/{len(records)}...")
        
        # Analyze with regex
        analysis = analyze_event_with_regex(url, title, snippet)
        
        # Update database
        cursor.execute("""
            UPDATE events_500 
            SET is_platform_page = ?, platform_name = ?, is_valid_event = ?,
                has_future_date = ?, event_date = ?, event_location = ?, event_type = ?
            WHERE id = ?
        """, (
            analysis['is_platform_page'],
            analysis['platform_name'],
            analysis['is_valid_event'],
            analysis['has_future_date'],
            analysis['event_date'],
            analysis['event_location'],
            analysis['event_type'],
            record_id
        ))
    
    conn.commit()
    conn.close()
    
    print(f"✅ Regex enrichment complete! Processed {len(records)} records")

def show_results():
    """Show enrichment results"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print(f"\n📊 REGEX ENRICHMENT RESULTS:")
    print("="*50)
    
    # Platform analysis
    cursor.execute("SELECT platform_name, COUNT(*) FROM events_500 WHERE platform_name IS NOT NULL GROUP BY platform_name ORDER BY COUNT(*) DESC")
    platforms = cursor.fetchall()
    print(f"\n🌐 PLATFORMS DETECTED:")
    for platform, count in platforms:
        print(f"  {platform}: {count}")
    
    # Valid events
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_valid_event = TRUE")
    valid_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_valid_event = FALSE")
    invalid_count = cursor.fetchone()[0]
    print(f"\n✅ VALID EVENTS: {valid_count}")
    print(f"❌ INVALID EVENTS: {invalid_count}")
    
    # Future events
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE has_future_date = TRUE")
    future_count = cursor.fetchone()[0]
    print(f"📅 FUTURE EVENTS: {future_count}")
    
    # Event types
    cursor.execute("SELECT event_type, COUNT(*) FROM events_500 WHERE event_type IS NOT NULL GROUP BY event_type ORDER BY COUNT(*) DESC")
    event_types = cursor.fetchall()
    print(f"\n🎯 EVENT TYPES:")
    for event_type, count in event_types:
        print(f"  {event_type}: {count}")
    
    # Sample results
    cursor.execute("""
        SELECT id, title, is_valid_event, has_future_date, event_type, platform_name
        FROM events_500 
        WHERE is_valid_event = TRUE AND has_future_date = TRUE
        LIMIT 5
    """)
    
    print(f"\n🔍 SAMPLE FUTURE VALID EVENTS:")
    for record_id, title, is_valid, has_future, event_type, platform in cursor.fetchall():
        print(f"  ID {record_id}: {title[:50]}... | Type: {event_type} | Platform: {platform}")
    
    conn.close()

def rollback_enrichment():
    """Remove enrichment columns (rollback)"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    columns_to_remove = [
        'is_platform_page',
        'platform_name', 
        'is_valid_event',
        'has_future_date',
        'event_date',
        'event_location',
        'event_type'
    ]
    
    print("⚠️  WARNING: This will remove all enrichment columns!")
    print("Columns to remove:", columns_to_remove)
    
    # Note: SQLite doesn't support DROP COLUMN directly
    # We'd need to recreate the table without these columns
    print("❌ SQLite doesn't support DROP COLUMN. Manual rollback required.")
    print("💡 To rollback: recreate table without enrichment columns")
    
    conn.close()

if __name__ == "__main__":
    print("🚀 Starting regex-only event enrichment...")
    
    # Step 1: Add columns
    add_enrichment_columns()
    
    # Step 2: Enrich all events with regex
    enrich_all_events()
    
    # Step 3: Show results
    show_results()
    
    print("\n✅ Regex enrichment complete!")
    print("💡 Run rollback_enrichment() if you want to remove these columns") 