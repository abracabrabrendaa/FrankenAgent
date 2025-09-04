#!/usr/bin/env python3
"""
Step 1a: Load all 500 events into SQLite database
Consolidate all events from cumulative analysis into a single table
"""

import json
import sqlite3
from datetime import datetime
from typing import List, Dict, Any

def create_events_database():
    """Create SQLite database and events table"""
    
    conn = sqlite3.connect('events_analysis.db')
    cursor = conn.cursor()
    
    # Create events table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY,
            url TEXT,
            title TEXT,
            domain TEXT,
            search_term TEXT,
            snippet TEXT,
            date_extracted TEXT,
            is_future BOOLEAN,
            is_july_22_forward BOOLEAN,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create index on URL for deduplication analysis
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_url ON events(url)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_domain ON events(domain)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_search_term ON events(search_term)')
    
    conn.commit()
    return conn

def load_all_events() -> List[Dict[str, Any]]:
    """Load all events from cumulative analysis file"""
    
    with open('crew_core/cumulative_analysis_20250722_163658.json', 'r') as f:
        data = json.load(f)
    
    return data['all_events']

def insert_events_to_db(conn: sqlite3.Connection, events: List[Dict[str, Any]]):
    """Insert all events into database"""
    
    cursor = conn.cursor()
    
    for event in events:
        cursor.execute('''
            INSERT INTO events (
                url, title, domain, search_term, snippet, 
                date_extracted, is_future, is_july_22_forward
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            event.get('url', ''),
            event.get('title', ''),
            event.get('domain', ''),
            event.get('search_term', ''),
            event.get('snippet', ''),
            event.get('date', None),
            event.get('is_future', False),
            event.get('is_july_22_forward', False)
        ))
    
    conn.commit()
    print(f"✅ Inserted {len(events)} events into database")

def analyze_database(conn: sqlite3.Connection):
    """Run basic analysis on the loaded data"""
    
    cursor = conn.cursor()
    
    # Basic counts
    cursor.execute('SELECT COUNT(*) FROM events')
    total_events = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(DISTINCT url) FROM events')
    unique_urls = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(DISTINCT domain) FROM events')
    unique_domains = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(DISTINCT search_term) FROM events')
    unique_search_terms = cursor.fetchone()[0]
    
    # Events with dates
    cursor.execute('SELECT COUNT(*) FROM events WHERE date_extracted IS NOT NULL')
    events_with_dates = cursor.fetchone()[0]
    
    # Future events
    cursor.execute('SELECT COUNT(*) FROM events WHERE is_future = 1')
    future_events = cursor.fetchone()[0]
    
    # July 22+ events
    cursor.execute('SELECT COUNT(*) FROM events WHERE is_july_22_forward = 1')
    july_22_events = cursor.fetchone()[0]
    
    # Duplicate analysis
    cursor.execute('''
        SELECT url, COUNT(*) as count 
        FROM events 
        GROUP BY url 
        HAVING COUNT(*) > 1 
        ORDER BY count DESC
    ''')
    duplicates = cursor.fetchall()
    
    print("\n" + "="*60)
    print("📊 EVENTS DATABASE ANALYSIS")
    print("="*60)
    print(f"Total Events: {total_events}")
    print(f"Unique URLs: {unique_urls}")
    print(f"Duplicate URLs: {total_events - unique_urls}")
    print(f"Unique Domains: {unique_domains}")
    print(f"Unique Search Terms: {unique_search_terms}")
    print(f"Events with Dates: {events_with_dates}")
    print(f"Future Events: {future_events}")
    print(f"July 22+ Events: {july_22_events}")
    
    print(f"\n🔍 TOP 10 DUPLICATE URLS:")
    for url, count in duplicates[:10]:
        print(f"   {count}x: {url[:80]}...")
    
    # Top domains
    cursor.execute('''
        SELECT domain, COUNT(*) as count 
        FROM events 
        GROUP BY domain 
        ORDER BY count DESC 
        LIMIT 10
    ''')
    top_domains = cursor.fetchall()
    
    print(f"\n�� TOP 10 DOMAINS:")
    for domain, count in top_domains:
        print(f"   {count}: {domain}")
    
    # Top search terms
    cursor.execute('''
        SELECT search_term, COUNT(*) as count 
        FROM events 
        GROUP BY search_term 
        ORDER BY count DESC 
        LIMIT 10
    ''')
    top_search_terms = cursor.fetchall()
    
    print(f"\n🔍 TOP 10 SEARCH TERMS:")
    for term, count in top_search_terms:
        print(f"   {count}: {term}")

def main():
    """Main execution"""
    print("🚀 STEP 1A: Loading all 500 events into SQLite database")
    print("="*60)
    
    # Create database
    print("📁 Creating database...")
    conn = create_events_database()
    
    # Load events
    print("📥 Loading events from cumulative analysis...")
    events = load_all_events()
    print(f"Found {len(events)} events to load")
    
    # Insert into database
    print("💾 Inserting events into database...")
    insert_events_to_db(conn, events)
    
    # Analyze
    print("📊 Running analysis...")
    analyze_database(conn)
    
    # Close connection
    conn.close()
    
    print(f"\n✅ COMPLETE! Database saved as 'events_analysis.db'")
    print("Next step: We can now query this database for detailed insights")

if __name__ == "__main__":
    main()
