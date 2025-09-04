#!/usr/bin/env python3
"""
Load exactly 500 raw Serper results into one simple table
No analysis, no filtering, just the data ready for enrichment
"""

import json
import sqlite3
from urllib.parse import urlparse

def create_simple_table():
    """Create one simple table for 500 results"""
    
    conn = sqlite3.connect('events_500.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS events_500 (
            id INTEGER PRIMARY KEY,
            url TEXT,
            title TEXT,
            snippet TEXT,
            search_term TEXT,
            position INTEGER,
            search_index INTEGER,
            domain TEXT
        )
    ''')
    
    conn.commit()
    return conn

def load_500_results():
    """Load exactly 500 results from the Serper files"""
    
    all_results = []
    
    # Load first file
    with open('crew_core/experimental_serper_results_20250722_161920.json', 'r') as f:
        results1 = json.load(f)
        all_results.extend(results1)
    
    # Load second file
    with open('crew_core/experimental_serper_results_v2_20250722_163343.json', 'r') as f:
        results2 = json.load(f)
        all_results.extend(results2)
    
    # Take exactly 500 results
    results_500 = all_results[:500]
    
    return results_500

def insert_500_to_db(conn, results):
    """Insert 500 results into database"""
    
    cursor = conn.cursor()
    
    for result in results:
        url = result.get('link', '')
        title = result.get('title', '')
        snippet = result.get('snippet', '')
        search_term = result.get('search_term', '')
        position = result.get('position', 0)
        search_index = result.get('search_index', 0)
        
        # Extract domain
        try:
            domain = urlparse(url).netloc
        except:
            domain = 'unknown'
        
        cursor.execute('''
            INSERT INTO events_500 (
                url, title, snippet, search_term, position, search_index, domain
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (url, title, snippet, search_term, position, search_index, domain))
    
    conn.commit()
    print(f"Loaded {len(results)} results into events_500 table")

def main():
    """Load 500 results into simple table"""
    
    print("Loading 500 raw results into simple table...")
    
    conn = create_simple_table()
    results = load_500_results()
    insert_500_to_db(conn, results)
    
    conn.close()
    
    print("Done. Table ready for enrichment.")

if __name__ == "__main__":
    main() 