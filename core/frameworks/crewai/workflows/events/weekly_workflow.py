#!/usr/bin/env python3
"""
Weekly Events Workflow - Orchestrates the complete weekly event discovery and curation process
Uses existing utilities and components with minimal new logic.
"""

import json
import time
from datetime import datetime
import sqlite3
import os

# Import existing utilities
from crew_core.tools.scrapegraph_oss_tool import ScrapeGraphUtils
from crew_core.utils.advanced_dedupe_utility import run_advanced_deduplication
from crew_core.utils.weekly_separation_utility import separate_events_by_week

class WeeklyEventsWorkflow:
    def __init__(self):
        """Initialize the weekly workflow with existing components"""
        self.scraper = ScrapeGraphUtils(
            min_delay_seconds=2.0,
            max_retries=3,
            timeout_seconds=30,
            max_calls_per_session=20
        )
        print("✅ Weekly workflow initialized")
    
    def step_0_choose_data_source(self):
        """Step 0: Choose between existing results or new scraping"""
        print("\n🤔 STEP 0: CHOOSE DATA SOURCE")
        print("=" * 40)
        
        # Check for existing results
        
        from pathlib import Path
        
        pattern = "weekly_events_direct_results_*.json"
        files = list(Path(".").glob(pattern))
        
        if not files:
            print("📋 No existing scraped results found")
            print("\n🤔 What would you like to do?")
            print("1. Proceed with new scraping")
            print("2. Exit workflow")
            
            while True:
                try:
                    choice = input("Enter your choice (1 or 2): ").strip()
                    if choice == "1":
                        print("🔄 Proceeding with new scraping...")
                        return "scrape"
                    elif choice == "2":
                        print("⏹️ Exiting workflow...")
                        exit(0)
                    else:
                        print("❌ Please enter 1 or 2")
                except KeyboardInterrupt:
                    print("\n\n⏹️ Operation cancelled by user")
                    exit(0)
                except Exception as e:
                    print(f"❌ Error reading input: {e}")
                    print("🔄 Defaulting to exit...")
                    exit(0)
        
        # Find latest file
        latest_file = max(files, key=lambda f: f.stat().st_mtime)
        latest_timestamp = latest_file.stat().st_mtime
        latest_time = datetime.fromtimestamp(latest_timestamp)
        time_diff = datetime.now() - latest_time
        
        print(f"📄 Found existing results: {latest_file.name}")
        print(f"⏰ Created: {latest_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🕒 Age: {time_diff.days} days, {time_diff.seconds // 3600} hours ago")
        
        # Show preview of existing data
        try:
            with open(latest_file, 'r') as f:
                data = json.load(f)
            
            total_events = 0
            for result in data:
                if result.get('success') and result.get('extracted_content'):
                    try:
                        content = json.loads(result['extracted_content'])
                        if isinstance(content.get('content'), list):
                            total_events += len(content['content'])
                        elif isinstance(content.get('content'), dict) and 'events' in content['content']:
                            total_events += len(content['content']['events'])
                    except:
                        continue
            
            print(f"📊 Total events in file: {total_events}")
            print(f"🔗 Sources: {len(data)} URLs scraped")
            
        except Exception as e:
            print(f"⚠️ Could not read existing file: {e}")
        
        # Ask user for choice
        while True:
            print("\n🤔 What would you like to do?")
            print("1. Use existing results (faster)")
            print("2. Run new scraping (fresh data)")
            
            try:
                choice = input("Enter your choice (1 or 2): ").strip()
                if choice == "1":
                    print("✅ Using existing scraped results")
                    self.existing_results_file = latest_file
                    return "existing"
                elif choice == "2":
                    print("🔄 Running new scraping")
                    return "scrape"
                else:
                    print("❌ Please enter 1 or 2")
            except KeyboardInterrupt:
                print("\n\n⏹️ Operation cancelled by user")
                exit(0)
            except Exception as e:
                print(f"❌ Error reading input: {e}")
                print("🔄 Defaulting to new scraping...")
                return "scrape"
    
    def step_1a_use_existing_results(self):
        """Step 1a: Use existing scraped results instead of scraping"""
        print("\n📄 STEP 1A: USING EXISTING RESULTS")
        print("=" * 40)
        
        if not hasattr(self, 'existing_results_file'):
            print("❌ No existing results file specified")
            return False
        
        print(f"📄 Using existing file: {self.existing_results_file.name}")
        
        # Load existing results
        with open(self.existing_results_file, 'r') as f:
            data = json.load(f)
        
        # Transform to match expected format
        transformed_results = []
        for result in data:
            transformed_result = {
                'url': result.get('url'),
                'platform': result.get('platform', 'eventbrite'),
                'success': result.get('success'),
                'extracted_content': result.get('extracted_content', '{}')
            }
            transformed_results.append(transformed_result)
        
        print(f"✅ Loaded {len(transformed_results)} existing results")
        
        # Store results for the next step
        self.scraping_results = transformed_results
        self.scraping_tasks = [{'platform': r.get('platform', 'unknown'), 'title': f"Existing {r.get('platform', 'unknown')} data"} for r in transformed_results]
        
        return True
    
    def step_1_scrape_events(self):
        """Step 1: Scrape Eventbrite and Lu.ma events"""
        print("\n🔍 STEP 1: SCRAPING EVENTS")
        print("=" * 40)
        
        # Load URLs from config
        with open('crew_core/utils/weekly_events_config.json', 'r') as f:
            config = json.load(f)
        
        eventbrite_urls = config.get('eventbrite', [])
        luma_urls = config.get('luma', [])
        
        print(f"📋 Loaded {len(eventbrite_urls)} Eventbrite URLs and {len(luma_urls)} Lu.ma URLs")
        
        # Create scraping tasks
        scraping_tasks = []
        
        # Eventbrite URLs
        for url in eventbrite_urls:
            category = url.split('/')[-2] if url.endswith('/') else url.split('/')[-1]
            title = f"Eventbrite {category.replace('-', ' ').title()} Events"
            
            scraping_tasks.append({
                'url': url,
                'prompt': 'Extract the first 10 event listings from this page, including featured, sponsored, or promoted events. Look for event titles, dates, times, locations, and prices. For prices, look for text like "From: $XX", "From: Free", "Free", "$XX", or similar price indicators. Return as JSON with an array of events, each containing: title, date, time, location, event_url, price',
                'platform': 'eventbrite',
                'title': title
            })
        
        # Lu.ma URLs
        for url in luma_urls:
            scraping_tasks.append({
                'url': url,
                'prompt': 'Extract the first 15 event listings from this Lu.ma Toronto events page. Look for event titles, dates, times, locations, prices, and event URLs. For each event, capture: title, date, time, location, price (if available), and any event URL. Return as JSON with an array of events, each containing: title, date, time, location, price, event_url',
                'platform': 'luma',
                'title': 'Lu.ma Toronto Events'
            })
        
        # Scrape all URLs
        results = self.scraper.scrape_multiple_urls(scraping_tasks, use_cache=True)
        
        # Process and save results
        successful_scrapes = 0
        for i, (task, result) in enumerate(zip(scraping_tasks, results), 1):
            if result['success']:
                successful_scrapes += 1
                print(f"✅ [{i}/{len(scraping_tasks)}] {task['platform']}: {task['title']}")
            else:
                print(f"❌ [{i}/{len(scraping_tasks)}] {task['platform']}: {task['title']} - {result.get('error', 'Unknown error')}")
        
        print(f"📊 Scraping complete: {successful_scrapes}/{len(scraping_tasks)} successful")
        
        # Store results for the next step
        self.scraping_results = results
        self.scraping_tasks = scraping_tasks
        
        return successful_scrapes == len(scraping_tasks)
    
    def step_1a_transform_and_save_results(self):
        """Step 1a: Transform scraping results to expected format and save to file"""
        print("\n💾 STEP 1A: TRANSFORM AND SAVE RESULTS")
        print("=" * 40)
        
        if not hasattr(self, 'scraping_results') or not self.scraping_results:
            print("❌ No scraping results to transform")
            return False
        
        # Transform scraping results to the format import_events_to_db() expects
        transformed_results = []
        
        for i, (task, result) in enumerate(zip(self.scraping_tasks, self.scraping_results)):
            if result.get('success') and result.get('data'):
                # Transform the data structure
                transformed_result = {
                    'url': result.get('url'),
                    'platform': task.get('platform', 'eventbrite'),
                    'success': result.get('success'),
                    'extracted_content': result.get('data', {}).get('content_str', '{}')
                }
                transformed_results.append(transformed_result)
                print(f"✅ Transformed result {i+1}: {list(transformed_result.keys())}")
            else:
                print(f"❌ Skipping failed result {i+1}")
        
        if not transformed_results:
            print("❌ No results to save")
            return False
        
        # Save to file in the expected format
        timestamp = int(time.time())
        filename = f"weekly_events_direct_results_{timestamp}.json"
        with open(filename, 'w') as f:
            json.dump(transformed_results, f, indent=2)
        
        print(f"💾 Saved {len(transformed_results)} transformed results to: {filename}")
        print(f"   Format now matches what import_events_to_db() expects")
        
        return True
    
    def step_1b_save_scraped_events(self):
        """Step 1b: Save scraped events to temp database"""
        print("\n💾 STEP 1B: SAVE SCRAPED EVENTS")
        print("=" * 40)
        
        try:
            from crew_core.utils.temp_events_db import import_events_to_db
            import_events_to_db()
            return True
        except Exception as e:
            print(f"❌ Error saving scraped events: {e}")
            return False
    
    def step_2_run_basic_deduplication(self):
        """Step 2: Run basic deduplication against main weekly DB"""
        print("\n🔄 STEP 2: BASIC DEDUPLICATION")
        print("=" * 40)
        
        try:
            from crew_core.utils.db_dedupe_utility import run_basic_deduplication
            removed_count, final_count = run_basic_deduplication()
            if removed_count >= 0:  # Success case
                print(f"✅ Basic deduplication complete: {final_count} unique events")
                return True
            else:
                print("❌ Basic deduplication failed")
                return False
        except Exception as e:
            print(f"❌ Error in basic deduplication: {e}")
            return False
    
    def step_3_run_advanced_deduplication(self):
        """Step 3: Run advanced deduplication pipeline"""
        print("\n🔄 STEP 3: ADVANCED DEDUPLICATION")
        print("=" * 40)
        
        removed_count, final_count = run_advanced_deduplication()
        if removed_count >= 0:  # Success case
            print(f"✅ Advanced deduplication complete: {final_count} unique events")
            return True
        else:
            print("❌ Advanced deduplication failed")
            return False
    
    def step_4_detect_event_types(self):
        """Step 4: Detect event types using keyword matching"""
        print("\n🏷️ STEP 4: EVENT TYPE DETECTION")
        print("=" * 40)
        
        try:
            from crew_core.utils.event_type_detection_utility import add_event_types_to_db
            success = add_event_types_to_db()
            if success:
                print("✅ Event type detection complete")
                return True
            else:
                print("❌ Event type detection failed")
                return False
        except Exception as e:
            print(f"❌ Error in event type detection: {e}")
            return False
    
    def step_6_score_by_keywords(self):
        """Step 6: Score events using keyword matching and filter out non-relevant events"""
        print("\n🔍 STEP 6: KEYWORD SCORING & FILTERING")
        print("=" * 40)
        
        try:
            from crew_core.utils.keyword_filter_utility import EventKeywordFilter
            
            # Get all events directly from temp database
            temp_db_path = "crew_core/data/temp_events.db"
            if not os.path.exists(temp_db_path):
                print("📋 No temp database found - skipping keyword scoring")
                return True
            
            # Initialize keyword filter and run auto-filtering
            filter_util = EventKeywordFilter()
            results = filter_util.auto_filter_database()
            
            if results:
                print(f"✅ Keyword scoring and filtering complete")
                print(f"📊 Removed {results['removed_events']} non-relevant events")
                print(f"📊 Kept {results['kept_events']} high-quality events")
                return True
            else:
                print("❌ Keyword filtering failed")
                return False
            
        except Exception as e:
            print(f"❌ Error in keyword scoring: {e}")
            return False
    
    def step_7_run_weekly_separation(self):
        """Step 7: Run weekly temporal separation"""
        print("\n📅 STEP 7: WEEKLY SEPARATION")
        print("=" * 40)
        
        success = separate_events_by_week(focus_weeks=1, visibility_weeks=2)
        if success:
            print("✅ Weekly separation complete")
            return True
        else:
            print("❌ Weekly separation failed")
            return False
    
    def step_5_pull_focus_week_from_storage(self):
        """Step 5: Pull focus week events back from storage for scoring"""
        print("\n📥 STEP 5: PULL FOCUS WEEK FROM STORAGE")
        print("=" * 40)
        
        try:
            from crew_core.utils.pull_db_utility import pull_focus_week_from_storage, get_storage_summary
            
            # Show storage summary for safety
            summary = get_storage_summary()
            if summary:
                print(f"🛡️ Storage Safety Check:")
                print(f"  📊 Total events in storage: {summary['total']}")
                print(f"  📅 Focus week events to pull: {summary['focus_week']}")
                print(f"  🔒 Events staying in storage: {summary['total'] - summary['focus_week']}")
            
            success = pull_focus_week_from_storage()
            if success:
                print("✅ Successfully pulled focus week events from storage")
                return True
            else:
                print("❌ Failed to pull focus week events from storage")
                return False
        except Exception as e:
            print(f"⚠️ Error pulling from storage: {e} - skipping pull step")
            return True
    
    def step_8_run_llm_scoring(self):
        """Step 8: Run LLM scoring on focus week events"""
        print("\n🎯 STEP 8: LLM SCORING")
        print("=" * 40)
        
        try:
            from crew_core.workflows.events.llm_scoring_workflow import run_llm_scoring_workflow
            
            success = run_llm_scoring_workflow()
            if success:
                print("✅ LLM scoring complete")
                return True
            else:
                print("❌ LLM scoring failed")
                return False
        except Exception as e:
            print(f"⚠️ LLM scoring error: {e} - skipping scoring step")
            return True
    
    def step_8_migrate_scored_events(self):
        """Step 8: Migrate scored events to weekly and conference databases"""
        print("\n📦 STEP 8: MIGRATE SCORED EVENTS")
        print("=" * 40)
        
        try:
            from crew_core.utils.migration_utility import migrate_scored_events
            
            success = migrate_scored_events()
            if success:
                print("✅ Migration complete")
                return True
            else:
                print("❌ Migration failed")
                return False
        except Exception as e:
            print(f"⚠️ Migration error: {e} - skipping migration step")
            return True
    
    def step_9_cleanup_temp_database(self):
        """Step 9: Clean up temporary database"""
        print("\n🧹 STEP 9: CLEANUP")
        print("=" * 40)
        
        try:
            # Get absolute paths from project root
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            temp_db_path = os.path.join(project_root, "crew_core", "data", "temp_events.db")
            
            if os.path.exists(temp_db_path):
                os.remove(temp_db_path)
                print(f"✅ Temp database cleared: {temp_db_path}")
            else:
                print("📁 Temp database not found - nothing to clean")
            
            return True
        except Exception as e:
            print(f"⚠️ Cleanup error: {e} - skipping cleanup step")
            return True
    
    def step_10_generate_digest(self):
        """Step 10: Generate digest"""
        print("\n📧 STEP 10: DIGEST GENERATION")
        print("=" * 40)
        
        try:
            from crew_core.workflows.events.digest_generator import DigestGenerator
            
            generator = DigestGenerator()
            digest = generator.generate_digest()
            filename = generator.save_digest(digest)
            
            print(f"✅ Digest generated and saved to: {filename}")
            return True
        except Exception as e:
            print(f"⚠️ Digest generation error: {e} - skipping digest step")
            return True
    
    def run_full_workflow(self):
        """Run the complete weekly workflow"""
        print("🚀 WEEKLY EVENTS WORKFLOW")
        print("=" * 50)
        print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 50)
        
        # Step 0: Choose data source
        print("\n🔄 Running: Choose Data Source")
        data_source_choice = self.step_0_choose_data_source()
        
        if data_source_choice == "existing":
            # Use existing results
            print("\n🔄 Running: Using Existing Results")
            if not self.step_1a_use_existing_results():
                print("❌ Failed to load existing results")
                return False
            
            # Skip scraping and transformation, go straight to saving
            print("\n🔄 Running: Save Scraped Events")
            if not self.step_1b_save_scraped_events():
                print("❌ Failed to save existing events")
                return False
        else:
            # Run full scraping workflow
            print("\n🔄 Running: Scraping")
            if not self.step_1_scrape_events():
                print("❌ Workflow failed at step: Scraping")
                return False
            
            print("\n🔄 Running: Transform and Save")
            if not self.step_1a_transform_and_save_results():
                print("❌ Workflow failed at step: Transform and Save")
                return False
            
            print("\n🔄 Running: Save Scraped Events")
            if not self.step_1b_save_scraped_events():
                print("❌ Workflow failed at step: Save Scraped Events")
                return False
        
        # Continue with the rest of the workflow
        remaining_steps = [
            ("Basic Deduplication", self.step_2_run_basic_deduplication),
            ("Advanced Deduplication", self.step_3_run_advanced_deduplication),
            ("Event Type Detection", self.step_4_detect_event_types),
            ("Pull from Storage", self.step_5_pull_focus_week_from_storage),
            ("Keyword Scoring", self.step_6_score_by_keywords),
            ("Separation", self.step_7_run_weekly_separation),
            ("LLM Scoring", self.step_8_run_llm_scoring),
            ("Migration", self.step_8_migrate_scored_events),
            ("Cleanup", self.step_9_cleanup_temp_database),
            ("Digest", self.step_10_generate_digest)
        ]
        
        for step_name, step_func in remaining_steps:
            print(f"\n🔄 Running: {step_name}")
            success = step_func()
            if not success:
                print(f"❌ Workflow failed at step: {step_name}")
                return False
        
        print("\n✅ WEEKLY WORKFLOW COMPLETE")
        print(f"Finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        return True

def main():
    """Main entry point for weekly workflow"""
    workflow = WeeklyEventsWorkflow()
    success = workflow.run_full_workflow()
    
    if success:
        print("\n🎉 Weekly workflow completed successfully!")
    else:
        print("\n💥 Weekly workflow failed!")
        exit(1)

if __name__ == "__main__":
    main() 