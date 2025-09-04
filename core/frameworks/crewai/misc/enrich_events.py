#!/usr/bin/env python3
"""
Event enrichment script - adds critical columns and runs LLM analysis
"""

import sqlite3
import json
import time
from typing import Dict, Any
import sys
import os

# Add the parent directory to path to import core modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load environment variables
from dotenv import load_dotenv
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(project_root, ".env"))

from core.llms.deepseek_chat import chat_with_deepseek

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

def create_llm_prompt(url: str, title: str, snippet: str) -> str:
    """Create LLM prompt for event analysis"""
    
    prompt = f"""
Analyze this event listing and return a JSON response with the following fields:

URL: {url}
Title: {title}
Snippet: {snippet}

Return ONLY a valid JSON object with these exact fields:
{{
  "is_platform_page": boolean,
  "platform_name": "string or null",
  "is_valid_event": boolean,
  "has_future_date": boolean,
  "event_date": "string or null",
  "event_location": "string or null",
  "event_type": "string or null"
}}

Rules:
- is_platform_page: true if this is a platform landing page (like Eventbrite homepage), false if it's an actual event page
- platform_name: name of the platform (Eventbrite, Meetup, LinkedIn, etc.) or null if not a platform page
- is_valid_event: true if this is actually an event (not a job posting, article, or general page)
- has_future_date: true if the event has a future date mentioned
- event_date: extract the date if mentioned, or null
- event_location: extract location (in-person, virtual, venue name) or null
- event_type: networking, conference, pitch, workshop, meetup, etc. or null

Return ONLY the JSON, no other text.
"""
    return prompt

def analyze_event_with_llm(url: str, title: str, snippet: str) -> Dict[str, Any]:
    """Analyze a single event with LLM"""
    
    try:
        # Create prompt
        prompt = create_llm_prompt(url, title, snippet)
        
        # Get response from LLM
        result = chat_with_deepseek(prompt)
        response = result.get('content', '')
        
        # Parse JSON response
        try:
            # Clean response - remove markdown code blocks if present
            cleaned_response = response.strip()
            if cleaned_response.startswith('```json'):
                cleaned_response = cleaned_response[7:]  # Remove ```json
            if cleaned_response.startswith('```'):
                cleaned_response = cleaned_response[3:]  # Remove ```
            if cleaned_response.endswith('```'):
                cleaned_response = cleaned_response[:-3]  # Remove ```
            
            result = json.loads(cleaned_response.strip())
            
            # Validate required fields
            required_fields = [
                'is_platform_page', 'platform_name', 'is_valid_event', 
                'has_future_date', 'event_date', 'event_location', 'event_type'
            ]
            
            for field in required_fields:
                if field not in result:
                    result[field] = None
            
            return result
            
        except json.JSONDecodeError:
            print(f"⚠️  Failed to parse JSON response: {response[:100]}...")
            return {
                'is_platform_page': None,
                'platform_name': None,
                'is_valid_event': None,
                'has_future_date': None,
                'event_date': None,
                'event_location': None,
                'event_type': None
            }
            
    except Exception as e:
        print(f"❌ LLM analysis failed: {e}")
        return {
            'is_platform_page': None,
            'platform_name': None,
            'is_valid_event': None,
            'has_future_date': None,
            'event_date': None,
            'event_location': None,
            'event_type': None
        }

def enrich_events_batch(start_id: int = 1, batch_size: int = 10):
    """Enrich events in batches"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    # Get total count
    cursor.execute("SELECT COUNT(*) FROM events_500")
    total_count = cursor.fetchone()[0]
    
    print(f"🚀 Starting enrichment of {total_count} events")
    print(f"📦 Processing batch starting from ID {start_id}, size {batch_size}")
    
    # Get batch of records
    cursor.execute("""
        SELECT id, url, title, snippet 
        FROM events_500 
        WHERE id >= ? 
        ORDER BY id 
        LIMIT ?
    """, (start_id, batch_size))
    
    records = cursor.fetchall()
    
    if not records:
        print("✅ No more records to process")
        return
    
    print(f"📊 Processing {len(records)} records...")
    
    for i, (record_id, url, title, snippet) in enumerate(records, 1):
        print(f"  [{i}/{len(records)}] Analyzing ID {record_id}: {title[:50]}...")
        
        # Analyze with LLM
        analysis = analyze_event_with_llm(url, title, snippet)
        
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
        
        # Small delay to avoid rate limiting
        time.sleep(1)
    
    conn.commit()
    conn.close()
    
    print(f"✅ Batch complete. Processed {len(records)} records")
    print(f"📈 Next batch should start from ID {start_id + len(records)}")

def show_progress():
    """Show enrichment progress"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    # Count enriched vs unenriched
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE is_valid_event IS NOT NULL")
    enriched_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM events_500")
    total_count = cursor.fetchone()[0]
    
    print(f"\n📊 ENRICHMENT PROGRESS:")
    print(f"  Enriched: {enriched_count}")
    print(f"  Total: {total_count}")
    print(f"  Progress: {enriched_count/total_count*100:.1f}%")
    
    # Show some sample results
    cursor.execute("""
        SELECT id, title, is_valid_event, has_future_date, event_type
        FROM events_500 
        WHERE is_valid_event IS NOT NULL
        LIMIT 5
    """)
    
    print(f"\n🔍 SAMPLE RESULTS:")
    for record_id, title, is_valid, has_future, event_type in cursor.fetchall():
        print(f"  ID {record_id}: {title[:40]}... | Valid: {is_valid} | Future: {has_future} | Type: {event_type}")
    
    conn.close()

if __name__ == "__main__":
    print("🚀 Starting event enrichment process...")
    
    # Step 1: Add columns
    add_enrichment_columns()
    
    # Step 2: Show current progress
    show_progress()
    
    # Step 3: Process first batch (can be run multiple times)
    enrich_events_batch(start_id=1, batch_size=10)
    
    # Step 4: Show updated progress
    show_progress()
    
    print("\n✅ Enrichment script complete!")
    print("💡 Run again with different start_id to continue processing") 