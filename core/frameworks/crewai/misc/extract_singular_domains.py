#!/usr/bin/env python3
"""
Extract singular domain events from the 185 curated events
Separate platform sources (Eventbrite, Meetup, Luma) from direct URL events
"""

import sqlite3
import json
from collections import defaultdict

def extract_singular_domains():
    """Extract events with singular domains (not platform sources)"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("🔍 EXTRACTING SINGULAR DOMAIN EVENTS")
    print("="*60)
    
    # First, let's see what we have in the database
    cursor.execute("SELECT COUNT(*) FROM events_500 WHERE filter_category = 'keeper'")
    keeper_count = cursor.fetchone()[0]
    print(f"Total keeper events: {keeper_count}")
    
    # Get all keeper events with their domain information
    cursor.execute("""
        SELECT id, url, title, snippet, domain, domain_group, domain_group_id,
               is_valid_event, event_type, event_location, has_future_date
        FROM events_500 
        WHERE filter_category = 'keeper'
        ORDER BY domain_group_id, id
    """)
    
    keeper_events = cursor.fetchall()
    print(f"Retrieved {len(keeper_events)} keeper events")
    
    # Group by domain_group to identify singular vs. grouped domains
    domain_groups = defaultdict(list)
    for event in keeper_events:
        domain_group = event[5]  # domain_group
        domain_groups[domain_group].append(event)
    
    print(f"\n📊 DOMAIN GROUP ANALYSIS:")
    print(f"Total domain groups: {len(domain_groups)}")
    
    # Identify platform sources
    platform_sources = {
        'eventbrite.com': 'Eventbrite',
        'meetup.com': 'Meetup', 
        'luma.com': 'Luma',
        'lu.ma': 'Luma'
    }
    
    # Categorize domain groups
    singular_domains = []
    platform_events = []
    grouped_domains = []
    
    for domain_group, events in domain_groups.items():
        if len(events) == 1:
            # Singular domain
            event = events[0]
            domain = event[4]  # domain
            
            # Check if it's a platform source
            is_platform = False
            platform_name = None
            for platform_domain, platform_label in platform_sources.items():
                if platform_domain in domain.lower():
                    is_platform = True
                    platform_name = platform_label
                    break
            
            if is_platform:
                platform_events.append({
                    'event': event,
                    'platform': platform_name,
                    'domain_group': domain_group
                })
            else:
                singular_domains.append({
                    'event': event,
                    'domain_group': domain_group
                })
        else:
            # Grouped domain (multiple events from same domain)
            grouped_domains.append({
                'domain_group': domain_group,
                'events': events,
                'count': len(events)
            })
    
    print(f"\n📋 CATEGORIZATION RESULTS:")
    print(f"  Singular domains (direct URLs): {len(singular_domains)}")
    print(f"  Platform events: {len(platform_events)}")
    print(f"  Grouped domains: {len(grouped_domains)}")
    
    # Show platform breakdown
    platform_counts = defaultdict(int)
    for item in platform_events:
        platform_counts[item['platform']] += 1
    
    print(f"\n🌐 PLATFORM BREAKDOWN:")
    for platform, count in platform_counts.items():
        print(f"  {platform}: {count} events")
    
    # Show grouped domains
    print(f"\n🔗 GROUPED DOMAINS ({len(grouped_domains)}):")
    for group in grouped_domains:
        domain_group = group['domain_group']
        count = group['count']
        primary_domain = group['events'][0][4]  # domain from first event
        print(f"  {domain_group}: {count} events (primary: {primary_domain})")
    
    # Show singular domains (direct URLs)
    print(f"\n🔹 SINGULAR DOMAINS - DIRECT URLS ({len(singular_domains)}):")
    for item in singular_domains:
        event = item['event']
        domain_group = item['domain_group']
        record_id, url, title, snippet, domain = event[0], event[1], event[2], event[3], event[4]
        print(f"  ID {record_id}: {domain}")
        print(f"    Title: {title[:60]}...")
        print(f"    URL: {url}")
        print()
    
    # Save results to JSON for further analysis
    results = {
        'singular_domains': [
            {
                'id': item['event'][0],
                'url': item['event'][1],
                'title': item['event'][2],
                'snippet': item['event'][3],
                'domain': item['event'][4],
                'domain_group': item['domain_group'],
                'is_valid_event': item['event'][7],
                'event_type': item['event'][8],
                'event_location': item['event'][9],
                'has_future_date': item['event'][10]
            }
            for item in singular_domains
        ],
        'platform_events': [
            {
                'id': item['event'][0],
                'url': item['event'][1],
                'title': item['event'][2],
                'snippet': item['event'][3],
                'domain': item['event'][4],
                'platform': item['platform'],
                'domain_group': item['domain_group'],
                'is_valid_event': item['event'][7],
                'event_type': item['event'][8],
                'event_location': item['event'][9],
                'has_future_date': item['event'][10]
            }
            for item in platform_events
        ],
        'grouped_domains': [
            {
                'domain_group': group['domain_group'],
                'count': group['count'],
                'primary_domain': group['events'][0][4],
                'events': [
                    {
                        'id': event[0],
                        'url': event[1],
                        'title': event[2],
                        'domain': event[4]
                    }
                    for event in group['events']
                ]
            }
            for group in grouped_domains
        ]
    }
    
    # Save to JSON file
    with open('singular_domain_analysis.json', 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n💾 Results saved to: singular_domain_analysis.json")
    
    # Summary for next steps
    print(f"\n🎯 NEXT STEPS:")
    print(f"  • {len(singular_domains)} direct URL events ready for scoring")
    print(f"  • {len(platform_events)} platform events for API scraping")
    print(f"  • {len(grouped_domains)} grouped domains for whitelist analysis")
    
    conn.close()
    
    return results

def show_singular_domain_details():
    """Show detailed information about singular domain events"""
    
    conn = sqlite3.connect('../events_500.db')
    cursor = conn.cursor()
    
    print("\n🔍 DETAILED SINGULAR DOMAIN ANALYSIS")
    print("="*60)
    
    # Get singular domain events (domain_group with count = 1)
    cursor.execute("""
        SELECT domain_group, COUNT(*) as count
        FROM events_500 
        WHERE filter_category = 'keeper'
        GROUP BY domain_group
        HAVING COUNT(*) = 1
    """)
    
    singular_groups = cursor.fetchall()
    
    print(f"Found {len(singular_groups)} singular domain groups")
    
    # Get details for each singular domain
    for domain_group, count in singular_groups:
        cursor.execute("""
            SELECT id, url, title, snippet, domain, 
                   is_valid_event, event_type, event_location, has_future_date
            FROM events_500 
            WHERE domain_group = ? AND filter_category = 'keeper'
        """, (domain_group,))
        
        event = cursor.fetchone()
        if event:
            record_id, url, title, snippet, domain, is_valid, event_type, location, has_future = event
            
            print(f"\n🔹 {domain}")
            print(f"  ID: {record_id}")
            print(f"  Title: {title}")
            print(f"  URL: {url}")
            print(f"  Valid: {is_valid} | Type: {event_type} | Location: {location}")
            print(f"  Has Future Date: {has_future}")
            print(f"  Snippet: {snippet[:100]}...")
    
    conn.close()

if __name__ == "__main__":
    results = extract_singular_domains()
    show_singular_domain_details() 