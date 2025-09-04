#!/usr/bin/env python3
"""
Debug Eventbrite domain grouping issue
"""

import sqlite3
from urllib.parse import urlparse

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

def debug_eventbrite_groups():
    """Debug Eventbrite domain grouping"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔍 DEBUGGING EVENTBRITE DOMAIN GROUPS")
    print("="*60)
    
    # Get all Eventbrite events with their domain info
    cursor.execute("""
        SELECT id, url, domain, domain_group, domain_group_id
        FROM events_500 
        WHERE url LIKE '%eventbrite%' OR domain LIKE '%eventbrite%'
        ORDER BY domain_group_id, id
    """)
    
    eventbrite_events = cursor.fetchall()
    
    print(f"Total Eventbrite events found: {len(eventbrite_events)}")
    
    # Group by domain_group
    groups = {}
    for record_id, url, domain, domain_group, domain_group_id in eventbrite_events:
        if domain_group not in groups:
            groups[domain_group] = []
        groups[domain_group].append((record_id, url, domain, domain_group_id))
    
    print(f"\n📊 EVENTBRITE DOMAIN GROUPS ({len(groups)} groups):")
    
    for group_name, events in groups.items():
        print(f"\n  🏷️  {group_name} ({len(events)} events):")
        for record_id, url, domain, group_id in events:
            extracted_domain = extract_domain(url)
            print(f"    ID {record_id}: {url}")
            print(f"      Stored domain: '{domain}'")
            print(f"      Extracted domain: '{extracted_domain}'")
            print(f"      Group ID: {group_id}")
    
    # Check for domain extraction issues
    print(f"\n🔍 DOMAIN EXTRACTION ANALYSIS:")
    
    cursor.execute("""
        SELECT DISTINCT domain, COUNT(*) as count
        FROM events_500 
        WHERE url LIKE '%eventbrite%' OR domain LIKE '%eventbrite%'
        GROUP BY domain
        ORDER BY count DESC
    """)
    
    domain_counts = cursor.fetchall()
    
    print(f"Unique domains found for Eventbrite events:")
    for domain, count in domain_counts:
        print(f"  '{domain}': {count} events")
    
    # Check for URL variations
    print(f"\n🔗 URL VARIATIONS:")
    
    cursor.execute("""
        SELECT DISTINCT url
        FROM events_500 
        WHERE url LIKE '%eventbrite%'
        ORDER BY url
    """)
    
    urls = cursor.fetchall()
    
    for (url,) in urls:
        extracted = extract_domain(url)
        print(f"  {url}")
        print(f"    → Extracted: '{extracted}'")
    
    # Check if there are any non-Eventbrite domains in Eventbrite groups
    print(f"\n🔍 CHECKING FOR MIXED DOMAINS:")
    
    cursor.execute("""
        SELECT domain_group, GROUP_CONCAT(DISTINCT domain) as domains, COUNT(*) as count
        FROM events_500 
        WHERE domain_group IN (
            SELECT DISTINCT domain_group 
            FROM events_500 
            WHERE url LIKE '%eventbrite%' OR domain LIKE '%eventbrite%'
        )
        GROUP BY domain_group
        ORDER BY domain_group
    """)
    
    mixed_groups = cursor.fetchall()
    
    for group_name, domains, count in mixed_groups:
        print(f"  {group_name} ({count} events): {domains}")
    
    conn.close()

if __name__ == "__main__":
    debug_eventbrite_groups() 