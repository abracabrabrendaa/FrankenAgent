#!/usr/bin/env python3
"""
Load all 500 raw Serper results into SQLite database
Include both filtered and non-filtered results for complete analysis
"""

import json
import sqlite3
import glob
from datetime import datetime
from typing import List, Dict, Any
from urllib.parse import urlparse

def create_raw_results_database():
    """Create SQLite database for all raw results"""
    
    conn = sqlite3.connect('events_analysis.db')
    cursor = conn.cursor()
    
    # Create raw_results table for all 500 results
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS raw_results (
            id INTEGER PRIMARY KEY,
            url TEXT,
            title TEXT,
            snippet TEXT,
            search_term TEXT,
            position INTEGER,
            search_index INTEGER,
            domain TEXT,
            is_filtered BOOLEAN DEFAULT 0,
            filter_reason TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create indexes
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_raw_url ON raw_results(url)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_raw_domain ON raw_results(domain)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_raw_search_term ON raw_results(search_term)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_raw_filtered ON raw_results(is_filtered)')
    
    conn.commit()
    return conn

def load_raw_serper_files() -> List[Dict[str, Any]]:
    """Load all raw Serper result files"""
    
    all_results = []
    
    # Find all Serper result files
    serper_files = glob.glob('crew_core/experimental_serper_results*.json')
    serper_files.extend(glob.glob('crew_core/experimental_serper_results_v2*.json'))
    
    print(f"Found {len(serper_files)} Serper result files:")
    for f in serper_files:
        print(f"  {f}")
    
    for filename in serper_files:
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
                
            if isinstance(data, list):
                all_results.extend(data)
                print(f"✅ Loaded {len(data)} results from {filename}")
            else:
                print(f"⚠️  Skipped {filename} - not a list format")
                
        except Exception as e:
            print(f"❌ Error loading {filename}: {e}")
    
    return all_results

def extract_domain(url: str) -> str:
    """Extract domain from URL"""
    try:
        return urlparse(url).netloc
    except:
        return 'unknown'

def determine_filter_reason(result: Dict[str, Any]) -> tuple[bool, str]:
    """Determine if result was filtered out and why"""
    
    title = result.get('title', '').lower()
    snippet = result.get('snippet', '').lower()
    url = result.get('link', '').lower()
    
    text = f"{title} {snippet}"
    
    # Check for non-event content
    non_event_keywords = [
        'job', 'career', 'hire', 'employment', 'position', 'recruit',
        'blog', 'article', 'news', 'press release', 'announcement',
        'about us', 'contact', 'home', 'services', 'products'
    ]
    
    if any(keyword in text for keyword in non_event_keywords):
        return True, 'non_event_content'
    
    # Check for past events
    past_indicators = ['2024', '2023', '2022', '2021', '2020', 'past', 'previous', 'last year']
    if any(indicator in text for indicator in past_indicators):
        return True, 'past_event'
    
    # Check for generic business pages
    if 'about' in url or 'contact' in url or 'services' in url:
        return True, 'generic_business_page'
    
    # Check for directory pages (not specific events)
    if any(pattern in url for pattern in ['/events/', '/event/', '/calendar/']):
        if not any(pattern in url for pattern in ['/e/', 'tickets-', 'event-']):
            return True, 'directory_page'
    
    # Check for low-quality results
    if len(title) < 10 or len(snippet) < 20:
        return True, 'low_quality'
    
    return False, 'kept'

def insert_raw_results_to_db(conn: sqlite3.Connection, results: List[Dict[str, Any]]):
    """Insert all raw results into database"""
    
    cursor = conn.cursor()
    
    # Get existing filtered events to mark them
    cursor.execute('SELECT url FROM events')
    filtered_urls = {row[0] for row in cursor.fetchall()}
    
    inserted_count = 0
    filtered_count = 0
    
    for result in results:
        url = result.get('link', '')
        title = result.get('title', '')
        snippet = result.get('snippet', '')
        search_term = result.get('search_term', '')
        position = result.get('position', 0)
        search_index = result.get('search_index', 0)
        
        domain = extract_domain(url)
        
        # Check if this was in the filtered events
        is_filtered = url in filtered_urls
        is_raw_filtered, filter_reason = determine_filter_reason(result)
        
        # If it was in filtered events, it wasn't filtered out
        if is_filtered:
            is_raw_filtered = False
            filter_reason = 'kept'
        
        cursor.execute('''
            INSERT INTO raw_results (
                url, title, snippet, search_term, position, search_index,
                domain, is_filtered, filter_reason
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            url, title, snippet, search_term, position, search_index,
            domain, is_raw_filtered, filter_reason
        ))
        
        inserted_count += 1
        if is_raw_filtered:
            filtered_count += 1
    
    conn.commit()
    print(f"✅ Inserted {inserted_count} raw results into database")
    print(f"   - {filtered_count} marked as filtered out")
    print(f"   - {inserted_count - filtered_count} marked as kept")

def analyze_raw_database(conn: sqlite3.Connection):
    """Analyze the raw results database"""
    
    cursor = conn.cursor()
    
    # Basic counts
    cursor.execute('SELECT COUNT(*) FROM raw_results')
    total_raw = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM raw_results WHERE is_filtered = 0')
    kept_results = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM raw_results WHERE is_filtered = 1')
    filtered_results = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(DISTINCT search_term) FROM raw_results')
    unique_search_terms = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(DISTINCT domain) FROM raw_results')
    unique_domains = cursor.fetchone()[0]
    
    # Filter reasons
    cursor.execute('''
        SELECT filter_reason, COUNT(*) as count 
        FROM raw_results 
        WHERE is_filtered = 1 
        GROUP BY filter_reason 
        ORDER BY count DESC
    ''')
    filter_reasons = cursor.fetchall()
    
    # Search term effectiveness
    cursor.execute('''
        SELECT search_term, 
               COUNT(*) as total,
               SUM(CASE WHEN is_filtered = 0 THEN 1 ELSE 0 END) as kept,
               SUM(CASE WHEN is_filtered = 1 THEN 1 ELSE 0 END) as filtered
        FROM raw_results 
        GROUP BY search_term 
        ORDER BY kept DESC
    ''')
    search_term_stats = cursor.fetchall()
    
    print("\n" + "="*80)
    print("📊 RAW RESULTS DATABASE ANALYSIS")
    print("="*80)
    print(f"Total Raw Results: {total_raw}")
    print(f"Results Kept: {kept_results} ({kept_results/total_raw*100:.1f}%)")
    print(f"Results Filtered: {filtered_results} ({filtered_results/total_raw*100:.1f}%)")
    print(f"Unique Search Terms: {unique_search_terms}")
    print(f"Unique Domains: {unique_domains}")
    
    print(f"\n🔍 FILTER REASONS:")
    for reason, count in filter_reasons:
        print(f"   {reason}: {count} ({count/filtered_results*100:.1f}%)")
    
    print(f"\n🏆 SEARCH TERM EFFECTIVENESS (Top 10 by kept results):")
    print(f"{'Search Term':<40} {'Total':<6} {'Kept':<6} {'Filtered':<8} {'Keep%':<6}")
    print("-" * 80)
    for term, total, kept, filtered in search_term_stats[:10]:
        keep_pct = kept/total*100 if total > 0 else 0
        print(f"{term[:39]:<40} {total:<6} {kept:<6} {filtered:<8} {keep_pct:<6.1f}%")
    
    # Domain analysis
    cursor.execute('''
        SELECT domain, 
               COUNT(*) as total,
               SUM(CASE WHEN is_filtered = 0 THEN 1 ELSE 0 END) as kept
        FROM raw_results 
        GROUP BY domain 
        HAVING total >= 3
        ORDER BY kept DESC
        LIMIT 10
    ''')
    domain_stats = cursor.fetchall()
    
    print(f"\n🏢 TOP DOMAINS BY KEPT RESULTS:")
    for domain, total, kept in domain_stats:
        keep_pct = kept/total*100 if total > 0 else 0
        print(f"   {domain}: {kept}/{total} kept ({keep_pct:.1f}%)")

def main():
    """Main execution"""
    print("🚀 LOADING ALL 500 RAW SERPER RESULTS INTO DATABASE")
    print("="*80)
    
    # Create database
    print("📁 Creating database...")
    conn = create_raw_results_database()
    
    # Load raw results
    print("📥 Loading raw Serper results...")
    raw_results = load_raw_serper_files()
    print(f"Found {len(raw_results)} total raw results")
    
    # Insert into database
    print("💾 Inserting raw results into database...")
    insert_raw_results_to_db(conn, raw_results)
    
    # Analyze
    print("📊 Running analysis...")
    analyze_raw_database(conn)
    
    # Close connection
    conn.close()
    
    print(f"\n✅ COMPLETE! All raw results loaded into 'events_analysis.db'")
    print("Now you can query both filtered and raw results for complete analysis!")

if __name__ == "__main__":
    main() 