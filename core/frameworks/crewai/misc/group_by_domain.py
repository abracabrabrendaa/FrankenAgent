#!/usr/bin/env python3
"""
Group events by domain with fuzzy matching
"""

import sqlite3
import re
from urllib.parse import urlparse
from collections import defaultdict
from difflib import SequenceMatcher

def extract_domain(url):
    """Extract domain from URL"""
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        # Remove www. prefix
        if domain.startswith('www.'):
            domain = domain[4:]
        return domain
    except:
        return None

def is_similar_domain(domain1, domain2, threshold=0.7):
    """Check if two domains are similar using fuzzy matching"""
    if not domain1 or not domain2:
        return False
    
    # Direct match
    if domain1 == domain2:
        return True
    
    # Check for subdomain relationships
    if domain1.endswith(domain2) or domain2.endswith(domain1):
        return True
    
    # Fuzzy string matching
    similarity = SequenceMatcher(None, domain1, domain2).ratio()
    return similarity >= threshold

def add_domain_group_columns():
    """Add columns for domain grouping"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    columns_to_add = [
        ('domain', 'TEXT'),
        ('domain_group', 'TEXT'),
        ('domain_group_id', 'INTEGER')
    ]
    
    for col_name, col_type in columns_to_add:
        try:
            cursor.execute(f"""
                ALTER TABLE events_500 
                ADD COLUMN {col_name} {col_type}
            """)
            print(f"✅ Added {col_name} column")
        except sqlite3.OperationalError as e:
            if "duplicate column name" in str(e):
                print(f"ℹ️  Column {col_name} already exists")
            else:
                raise e
    
    conn.commit()
    conn.close()

def extract_and_group_domains():
    """Extract domains and group similar ones"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔍 Extracting domains...")
    
    # Get all URLs
    cursor.execute("SELECT id, url FROM events_500")
    records = cursor.fetchall()
    
    # Extract domains
    domain_map = {}
    for record_id, url in records:
        domain = extract_domain(url)
        if domain:
            domain_map[record_id] = domain
    
    print(f"Extracted domains for {len(domain_map)} records")
    
    # Group similar domains
    print("🔍 Grouping similar domains...")
    
    domain_groups = []
    processed_domains = set()
    
    for record_id, domain in domain_map.items():
        if domain in processed_domains:
            continue
        
        # Find similar domains
        similar_domains = [domain]
        similar_records = [record_id]
        
        for other_id, other_domain in domain_map.items():
            if other_id != record_id and other_domain not in processed_domains:
                if is_similar_domain(domain, other_domain):
                    similar_domains.append(other_domain)
                    similar_records.append(other_id)
        
        # Create group
        if len(similar_domains) > 1:
            group_name = f"group_{len(domain_groups) + 1}"
            domain_groups.append({
                'group_id': len(domain_groups) + 1,
                'group_name': group_name,
                'primary_domain': domain,
                'all_domains': similar_domains,
                'record_ids': similar_records
            })
            
            # Mark all domains in this group as processed
            for d in similar_domains:
                processed_domains.add(d)
        else:
            # Single domain (no group)
            domain_groups.append({
                'group_id': len(domain_groups) + 1,
                'group_name': f"single_{domain.replace('.', '_')}",
                'primary_domain': domain,
                'all_domains': [domain],
                'record_ids': [record_id]
            })
            processed_domains.add(domain)
    
    print(f"Created {len(domain_groups)} domain groups")
    
    # Update database
    print("💾 Updating database...")
    
    for group in domain_groups:
        for record_id in group['record_ids']:
            cursor.execute("""
                UPDATE events_500 
                SET domain = ?, domain_group = ?, domain_group_id = ?
                WHERE id = ?
            """, (group['primary_domain'], group['group_name'], group['group_id'], record_id))
    
    conn.commit()
    conn.close()
    
    return domain_groups

def show_domain_analysis():
    """Show domain grouping analysis"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print(f"\n📊 DOMAIN GROUPING ANALYSIS")
    print("="*60)
    
    # Get domain group stats
    cursor.execute("""
        SELECT domain_group, COUNT(*) as count, 
               MIN(domain) as primary_domain,
               GROUP_CONCAT(DISTINCT domain) as all_domains
        FROM events_500 
        WHERE domain IS NOT NULL
        GROUP BY domain_group
        ORDER BY count DESC
    """)
    
    groups = cursor.fetchall()
    
    print(f"Total domain groups: {len(groups)}")
    
    # Show top groups
    print(f"\n🏆 TOP DOMAIN GROUPS:")
    for i, (group_name, count, primary_domain, all_domains) in enumerate(groups[:10]):
        print(f"  {i+1}. {group_name}: {count} events")
        print(f"     Primary: {primary_domain}")
        if ',' in all_domains:
            print(f"     All domains: {all_domains}")
        print()
    
    # Show single domains
    single_domains = [g for g in groups if g[1] == 1]
    print(f"\n🔹 SINGLE DOMAINS ({len(single_domains)}):")
    for group_name, count, primary_domain, _ in single_domains[:5]:
        print(f"  {primary_domain}")
    
    if len(single_domains) > 5:
        print(f"  ... and {len(single_domains) - 5} more")
    
    # Show events without domains
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE domain IS NULL")
    no_domain_count = cursor.fetchone()[0]
    print(f"\n❌ Events without domains: {no_domain_count}")
    
    # Show sample events from top groups
    print(f"\n🔍 SAMPLE EVENTS FROM TOP GROUPS:")
    for group_name, count, primary_domain, _ in groups[:3]:
        cursor.execute("""
            SELECT id, title, url, filter_category
            FROM events_500 
            WHERE domain_group = ?
            LIMIT 2
        """, (group_name,))
        
        print(f"\n  📍 {group_name} ({count} events):")
        for record_id, title, url, filter_cat in cursor.fetchall():
            print(f"    ID {record_id}: {title[:50]}...")
            print(f"      Category: {filter_cat}")
    
    conn.close()

def show_domain_breakdown():
    """Show detailed domain breakdown"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print(f"\n📋 DETAILED DOMAIN BREAKDOWN")
    print("="*60)
    
    # Get all groups with their stats
    cursor.execute("""
        SELECT 
            domain_group,
            COUNT(*) as total_events,
            SUM(CASE WHEN filter_category = 'keeper' THEN 1 ELSE 0 END) as keepers,
            SUM(CASE WHEN filter_category = 'duplicate' THEN 1 ELSE 0 END) as duplicates,
            SUM(CASE WHEN filter_category = 'platform' THEN 1 ELSE 0 END) as platforms,
            SUM(CASE WHEN filter_category = 'invalid' THEN 1 ELSE 0 END) as invalid,
            MIN(domain) as primary_domain
        FROM events_500 
        WHERE domain IS NOT NULL
        GROUP BY domain_group
        ORDER BY total_events DESC
    """)
    
    groups = cursor.fetchall()
    
    print(f"{'Group':<20} {'Total':<6} {'Keepers':<8} {'Dups':<6} {'Platforms':<10} {'Invalid':<8} {'Primary Domain'}")
    print("-" * 80)
    
    for group_name, total, keepers, dups, platforms, invalid, primary_domain in groups:
        print(f"{group_name:<20} {total:<6} {keepers:<8} {dups:<6} {platforms:<10} {invalid:<8} {primary_domain}")
    
    conn.close()

if __name__ == "__main__":
    print("🚀 Starting domain grouping...")
    
    # Step 1: Add columns
    add_domain_group_columns()
    
    # Step 2: Extract and group domains
    domain_groups = extract_and_group_domains()
    
    # Step 3: Show analysis
    show_domain_analysis()
    
    # Step 4: Show detailed breakdown
    show_domain_breakdown()
    
    print("\n✅ Domain grouping complete!") 