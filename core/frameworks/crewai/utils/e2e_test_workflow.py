#!/usr/bin/env python3
"""
End-to-End Test for Weekly Event Workflow
Creates fake data and tests the entire pipeline
"""

import sqlite3
import os
import json
from datetime import datetime, timedelta

def create_temp_database():
    """Create temp_events.db with fake event data including different dates"""
    db_path = "crew_core/data/temp_events.db"
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    # Remove existing database
    if os.path.exists(db_path):
        os.remove(db_path)
    
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        
        # Create events table with exact schema expected by utilities
        cursor.execute("""
            CREATE TABLE events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                date TEXT,
                normalized_date TEXT,
                time TEXT,
                location TEXT,
                event_url TEXT,
                price TEXT,
                platform TEXT,
                source_url TEXT,
                raw_data TEXT,
                event_type TEXT DEFAULT 'unknown'
            )
        """)
        
        # Enhanced fake event data with different dates for testing time separation
        fake_events = [
            # FOCUS WEEK EVENTS (≤7 days) - for LLM scoring
            ("Toronto Tech Summit 2025", "Tomorrow", "2025-08-21", "6:00 PM", "Metro Convention Centre", "https://techsummit.com", "Free", "Eventbrite", "https://eventbrite.com", '{"description": "Annual tech conference"}'),
            ("AI Conference & Expo", "Tomorrow", "2025-08-21", "9:00 AM", "Sheraton Centre", "https://aiexpo.com", "$50", "Lu.ma", "https://lu.ma", '{"description": "AI industry conference"}'),
            ("Startup Pitch Night", "Day after tomorrow", "2025-08-22", "7:00 PM", "Innovation Hub", "https://pitch.com", "Free", "Eventbrite", "https://eventbrite.com", '{"description": "Startup pitch competition"}'),
            ("Tech Networking Mixer", "This Friday", "2025-08-22", "7:00 PM", "Downtown Bar", "https://mixer.com", "$15", "Eventbrite", "https://eventbrite.com", '{"description": "Casual networking event"}'),
            ("Coffee & Connect", "This Saturday", "2025-08-23", "9:00 AM", "Starbucks Downtown", "https://coffee.com", "Free", "Lu.ma", "https://lu.ma", '{"description": "Morning networking"}'),
            
            # VISIBILITY WEEK EVENTS (8-14 days) - for reporting + storage
            ("Blockchain Summit 2025", "Next Tuesday", "2025-08-26", "10:00 AM", "Convention Center", "https://blockchain.com", "$100", "Eventbrite", "https://eventbrite.com", '{"description": "Blockchain industry summit"}'),
            ("Data Science Meetup", "Next Wednesday", "2025-08-27", "6:30 PM", "Tech Office", "https://datascience.com", "Free", "Lu.ma", "https://lu.ma", '{"description": "Data science networking"}'),
            ("Venture Capital Forum", "Next Thursday", "2025-08-28", "5:00 PM", "Financial District", "https://vcforum.com", "$75", "Eventbrite", "https://eventbrite.com", '{"description": "VC networking event"}'),
            
            # STORAGE EVENTS (>14 days) - for future reference
            ("Q4 Tech Conference", "September 15", "2025-09-15", "9:00 AM", "Grand Hotel", "https://q4tech.com", "$200", "Eventbrite", "https://eventbrite.com", '{"description": "Quarterly tech conference"}'),
            ("Annual Startup Awards", "October 10", "2025-10-10", "7:00 PM", "Awards Hall", "https://awards.com", "$150", "Lu.ma", "https://lu.ma", '{"description": "Annual startup awards ceremony"}'),
        ]
        
        # Insert fake events
        for event in fake_events:
            cursor.execute("""
                INSERT INTO events (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, event + ('unknown',))  # Add default event_type
        
        conn.commit()
        print(f"✅ Created temp_events.db with {len(fake_events)} fake events (different dates)")
        return len(fake_events)

def create_pseudo_weekly_database():
    """Create pseudo weekly_events.db with matching schema to temp_events.db"""
    db_path = "crew_core/data/pseudo_weekly_events.db"
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    # Remove existing database
    if os.path.exists(db_path):
        os.remove(db_path)
    
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        
        # Create events table with EXACT same schema as temp_events.db
        cursor.execute("""
            CREATE TABLE events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                date TEXT,
                normalized_date TEXT,
                time TEXT,
                location TEXT,
                event_url TEXT,
                price TEXT,
                platform TEXT,
                source_url TEXT,
                raw_data TEXT,
                event_type TEXT DEFAULT 'unknown'
            )
        """)
        
        # Insert some existing events (to test deduplication)
        existing_events = [
            ("Toronto Tech Summit 2025", "Tomorrow", "2025-08-21", "6:00 PM", "Metro Convention Centre", "https://techsummit.com", "Free", "Eventbrite", "https://eventbrite.com", '{"description": "Annual tech conference"}', "conference"),
            ("AI Conference & Expo", "Tomorrow", "2025-08-21", "9:00 AM", "Sheraton Centre", "https://aiexpo.com", "$50", "Lu.ma", "https://lu.ma", '{"description": "AI industry conference"}', "conference"),
            ("Old Networking Event", "Last week", "2025-08-15", "7:00 PM", "Old Location", "https://old.com", "Free", "Eventbrite", "https://eventbrite.com", '{"description": "Previous networking event"}', "networking"),
        ]
        
        for event in existing_events:
            cursor.execute("""
                INSERT INTO events (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, event)
        
        conn.commit()
        print(f"✅ Created pseudo_weekly_events.db with {len(existing_events)} existing events")
        return len(existing_events)

def create_pseudo_conferences_database():
    """Create pseudo events_conferences.db with real schema"""
    db_path = "crew_core/data/pseudo_events_conferences.db"
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    # Remove existing database
    if os.path.exists(db_path):
        os.remove(db_path)
    
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        
        # Create events table with real conferences schema
        cursor.execute("""
            CREATE TABLE events_conferences (
                id INT,
                url TEXT,
                title TEXT,
                snippet TEXT,
                search_term TEXT,
                position REAL,
                search_index INT,
                domain TEXT,
                duplicate_group_id INT,
                is_platform_page NUM,
                platform_name TEXT,
                is_valid_event NUM,
                has_future_date NUM,
                event_date TEXT,
                event_location TEXT,
                event_type TEXT,
                is_after_july_22_2025 NUM,
                filter_category TEXT,
                is_positive_event NUM,
                marsdd_deduped NUM,
                domain_group TEXT,
                domain_group_id INT,
                singular_domain INT,
                eventbrite_event INT,
                key_sites NUM,
                indices INT
            )
        """)
        
        # Insert some existing conference events
        existing_conferences = [
            ("https://techsummit.com", "Toronto Tech Summit 2025", '{"description": "Annual tech conference"}', "2025-08-21", "Metro Convention Centre", "conference", "Eventbrite"),
            ("https://aiexpo.com", "AI Conference & Expo", '{"description": "AI industry conference"}', "2025-08-21", "Sheraton Centre", "conference", "Lu.ma"),
        ]
        
        for event in existing_conferences:
            cursor.execute("""
                INSERT INTO events_conferences (url, title, snippet, event_date, event_location, event_type, platform_name)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, event)
        
        conn.commit()
        print(f"✅ Created pseudo_events_conferences.db with {len(existing_conferences)} existing conferences")
        return len(existing_conferences)

def test_basic_deduplication():
    """Test basic deduplication against pseudo databases"""
    print("\n🔍 TESTING BASIC DEDUPLICATION")
    print("=" * 40)
    
    # Import and test the utility
    try:
        from db_dedupe_utility import compare_temp_vs_all_dbs
        
        # Temporarily modify the database paths to use our pseudo databases
        import db_dedupe_utility
        
        # Create missing databases first
        missing_dbs = [
            "crew_core/data/pseudo_events_investor_innovation.db",
            "crew_core/data/pseudo_events_platforms.db"
        ]
        
        for db_path in missing_dbs:
            os.makedirs(os.path.dirname(db_path), exist_ok=True)
            with sqlite3.connect(db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, title TEXT, normalized_date TEXT, time TEXT, location TEXT, platform TEXT)")
                conn.commit()
        
        # Run deduplication (it will use the hardcoded paths, but we've created the missing ones)
        result = compare_temp_vs_all_dbs()
        
        if result:
            print("✅ Basic deduplication test passed")
            return True
        else:
            print("❌ Basic deduplication test failed")
            return False
            
    except Exception as e:
        print(f"❌ Basic deduplication test error: {e}")
        return False

def test_event_type_detection():
    """Test event type detection"""
    print("\n🔍 TESTING EVENT TYPE DETECTION")
    print("=" * 40)
    
    try:
        from event_type_detection_utility import add_event_types_to_db
        
        result = add_event_types_to_db()
        
        if result:
            print("✅ Event type detection test passed")
            
            # Verify results
            with sqlite3.connect("crew_core/data/temp_events.db") as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT event_type, COUNT(*) FROM events GROUP BY event_type")
                results = cursor.fetchall()
                
                print("📊 Event type distribution:")
                for event_type, count in results:
                    print(f"   {event_type}: {count}")
            
            return True
        else:
            print("❌ Event type detection test failed")
            return False
            
    except Exception as e:
        print(f"❌ Event type detection test error: {e}")
        return False

def test_keyword_scoring():
    """Test keyword scoring"""
    print("\n🔍 TESTING KEYWORD SCORING")
    print("=" * 40)
    
    try:
        from keyword_filter_utility import EventKeywordFilter
        
        filter_util = EventKeywordFilter()
        
        # Test individual event scoring
        test_events = [
            ("Toronto Tech Summit 2025", "Metro Convention Centre", "Eventbrite"),
            ("Yoga in the Park", "High Park", "Eventbrite"),
            ("Startup Drinks", "Queen West Pub", "Eventbrite"),
        ]
        
        print("📊 Testing keyword scoring:")
        for title, location, platform in test_events:
            score, matched_keywords, exclusion_found = filter_util.calculate_keyword_score(title, location, platform)
            print(f"   '{title}': Score {score} (keywords: {matched_keywords[:2]}, exclusions: {exclusion_found})")
        
        print("✅ Keyword scoring test passed")
        return True
        
    except Exception as e:
        print(f"❌ Keyword scoring test error: {e}")
        return False

def test_advanced_deduplication():
    """Test advanced deduplication"""
    print("\n🔍 TESTING ADVANCED DEDUPLICATION")
    print("=" * 40)
    
    try:
        from advanced_dedupe_utility import run_advanced_deduplication
        
        result = run_advanced_deduplication()
        
        if result:
            print("✅ Advanced deduplication test passed")
            return True
        else:
            print("❌ Advanced deduplication test failed")
            return False
            
    except Exception as e:
        print(f"❌ Advanced deduplication test error: {e}")
        return False

def test_time_separation():
    """Test time separation"""
    print("\n🔍 TESTING TIME SEPARATION")
    print("=" * 40)
    
    try:
        from weekly_separation_utility import separate_events_by_week
        
        # Run separation
        result = separate_events_by_week()
        
        if result:
            print("✅ Time separation test passed")
            return True
        else:
            print("❌ Time separation test failed")
            return False
            
    except Exception as e:
        print(f"❌ Time separation test error: {e}")
        return False

def test_migration():
    """Test migration utility"""
    print("\n🔍 TESTING MIGRATION")
    print("=" * 40)
    
    try:
        from migration_utility import migrate_scored_events
        
        # Test migration to pseudo databases
        weekly_db_path = "crew_core/data/pseudo_weekly_events.db"
        conferences_db_path = "crew_core/data/pseudo_events_conferences.db"
        
        print(f"📊 Testing migration to pseudo databases:")
        print(f"  Weekly: {weekly_db_path}")
        print(f"  Conferences: {conferences_db_path}")
        
        result = migrate_scored_events(weekly_db_path, conferences_db_path)
        
        if result:
            print("✅ Migration test passed")
            
            # Verify results
            import sqlite3
            with sqlite3.connect(weekly_db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM events")
                weekly_count = cursor.fetchone()[0]
                print(f"  Pseudo weekly_events.db: {weekly_count} events")
            
            with sqlite3.connect(conferences_db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM events_conferences")
                conf_count = cursor.fetchone()[0]
                print(f"  Pseudo events_conferences.db: {conf_count} events")
            
            return True
        else:
            print("❌ Migration test failed")
            return False
        
    except Exception as e:
        print(f"❌ Migration test error: {e}")
        return False

def test_digest_generation():
    """Test digest generation"""
    print("\n🔍 TESTING DIGEST GENERATION")
    print("=" * 40)
    
    try:
        from crew_core.workflows.events.digest_generator import DigestGenerator
        
        # Create digest generator
        generator = DigestGenerator()
        
        print("📧 Testing digest generation...")
    
        
        # Test getting conference events
        conference_events = generator.get_conference_events()
        print(f"  Conference events found: {len(conference_events)}")
        
        # Test generating digest
        digest = generator.generate_digest()
        if digest:
            print("✅ Digest generated successfully")
            print(f"  Digest length: {len(digest)} characters")
            return True
        else:
            print("❌ Digest generation failed")
            return False
        
    except Exception as e:
        print(f"❌ Digest test error: {e}")
        return False

def run_e2e_test():
    """Run the complete end-to-end test"""
    print("🧪 END-TO-END WORKFLOW TEST")
    print("=" * 50)
    
    # Step 1: Create test databases
    print("📁 STEP 1: Creating test databases...")
    temp_count = create_temp_database()
    weekly_count = create_pseudo_weekly_database()
    conferences_count = create_pseudo_conferences_database()
    
    print(f"📊 Created {temp_count} temp events, {weekly_count} existing weekly events, {conferences_count} existing conferences")
    
    # Step 2: Test each component
    print("\n🔍 STEP 2: Testing individual components...")
    
    tests = [
        ("Basic Deduplication", test_basic_deduplication),
        ("Event Type Detection", test_event_type_detection),
        ("Keyword Scoring", test_keyword_scoring),
        ("Advanced Deduplication", test_advanced_deduplication),
        ("Time Separation", test_time_separation),
        ("Migration", test_migration),
        ("Digest Generation", test_digest_generation),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")
    
    # Step 3: Show results
    print(f"\n📊 TEST RESULTS: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED! Ready for integration.")
    else:
        print("⚠️  Some tests failed. Check errors above.")
    
    return passed == total

if __name__ == "__main__":
    run_e2e_test()
