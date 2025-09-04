#!/usr/bin/env python3
"""
View the 500 results table in proper table format
"""

import sqlite3
import pandas as pd

def view_table_proper():
    """View the 500 results table in proper table format"""
    
    conn = sqlite3.connect('events_500.db')
    
    # Load data into pandas for better display
    df = pd.read_sql_query("SELECT * FROM events_500", conn)
    
    print("📋 TABLE STRUCTURE:")
    print("="*80)
    print(f"Total Records: {len(df)}")
    print(f"Columns: {list(df.columns)}")
    
    print("\n📊 FIRST 10 ROWS (PROPER TABLE):")
    print("="*120)
    
    # Display first 10 rows in table format
    display_df = df.head(10)[['id', 'search_term', 'domain', 'title']]
    display_df['title'] = display_df['title'].str[:60] + '...'
    
    print(display_df.to_string(index=False))
    
    print("\n🔍 SEARCH TERMS SUMMARY:")
    print("="*50)
    search_term_counts = df['search_term'].value_counts()
    print(f"Total unique search terms: {len(search_term_counts)}")
    print(f"Results per search term: {len(df) // len(search_term_counts)}")
    
    print("\n🌐 TOP DOMAINS:")
    print("="*50)
    domain_counts = df['domain'].value_counts().head(10)
    for domain, count in domain_counts.items():
        print(f"  {domain}: {count}")
    
    conn.close()

if __name__ == "__main__":
    view_table_proper() 