# Weekly Events Workflow Fix Log

## Overview
This document tracks all the fixes and improvements made to the weekly events workflow system, from initial issues through final resolution. The workflow processes event discovery, deduplication, filtering, scoring, and digest generation.

## Initial State Issues
- Workflow was failing due to schema mismatches between databases
- Path resolution issues causing utilities to fail
- Events were being moved to storage but never pulled back for processing
- Keyword filtering was too aggressive, removing valid events
- Workflow order was incorrect (filtering happened before events were available)

---

## 1. Database Schema Alignment

### Problem
Multiple databases had inconsistent schemas:
- `temp_events.db` - Temporary storage for scraped events
- `weekly_events.db` - Final processed events for digest generation
- `events_conferences.db` - Conference-specific events
- `storage_events.db` - Long-term storage for future events

### Solution
**File: `crew_core/utils/temp_events_db.py`**
- Updated `CREATE TABLE` statement to include `event_type TEXT DEFAULT 'unknown'`
- Modified `INSERT` statement to handle the new `event_type` column
- Added robust JSON parsing for inconsistent scraped data structures

**File: `crew_core/utils/migration_utility.py`**
- Modified `migrate_to_weekly_db` to create `weekly_events.db` with schema matching digest generator expectations
- Added fields: `event_date`, `snippet`, `url`, `scoring`, `reasoning`
- Updated field mapping: `normalized_date` → `event_date`, `location` → `snippet`, `event_url` → `url`
- Used `keyword_score` from temp database as initial `scoring` value

---

## 2. Path Resolution Fixes

### Problem
Utilities were using relative paths that failed when run from different directories, causing "database not found" errors.

### Solution
**Files Updated:**
- `crew_core/utils/db_dedupe_utility.py`
- `crew_core/utils/migration_utility.py`
- `crew_core/utils/weekly_separation_utility.py`
- `crew_core/workflows/events/llm_scoring_workflow.py`
- `crew_core/utils/temp_events_db.py`
- `crew_core/utils/event_type_detection_utility.py`
- `crew_core/utils/advanced_dedupe_utility.py`
- `crew_core/workflows/events/weekly_workflow.py`

**Change Made:**
```python
# Before: Relative paths
temp_db_path = "crew_core/data/temp_events.db"

# After: Absolute paths from project root
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
temp_db_path = os.path.join(project_root, "crew_core", "data", "temp_events.db")
```

---

## 3. Basic Deduplication Enhancement

### Problem
Basic deduplication was only checking against some databases, missing events in `storage_events.db`.

### Solution
**File: `crew_core/utils/db_dedupe_utility.py`**
- Added `storage_events.db` to the list of target databases for deduplication
- Updated `target_dbs` list to include all relevant databases:
  ```python
  target_dbs = [
      os.path.join(project_root, "crew_core", "data", "weekly_events.db"),
      os.path.join(project_root, "DBs", "Databases", "events", "events_conferences.db"), 
      os.path.join(project_root, "DBs", "Databases", "events", "events_investor_innovation.db"),
      os.path.join(project_root, "DBs", "Databases", "events", "events_platforms.db"),
      os.path.join(project_root, "crew_core", "data", "storage_events.db")  # NEW
  ]
  ```

---

## 4. Storage Deduplication Implementation

### Problem
Events were being blindly appended to `storage_events.db` without checking for duplicates, causing data bloat.

### Solution
**File: `crew_core/utils/weekly_separation_utility.py`**
- Added deduplication logic when inserting into `storage_events.db`
- Before inserting events, check if an event with same `title`, `normalized_date`, and `platform` already exists
- Added reporting for skipped duplicates during storage insertion
- Added schema check/alter for `storage_events.db` to ensure `event_type` column exists

**Code Added:**
```python
# Check if event already exists in storage (avoid duplicates)
storage_cursor.execute("""
    SELECT id FROM events 
    WHERE title = ? AND normalized_date = ? AND platform = ?
""", (title, normalized_date, platform))

if not storage_cursor.fetchone():
    # Insert new event
    storage_cursor.execute("""
        INSERT INTO events (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type))
    visibility_added += 1
else:
    visibility_duplicates += 1
```

---

## 5. Keyword Filtering Refinement

### Problem
Keyword filtering was too aggressive, removing events based on venue descriptors (e.g., "art", "college", "university") rather than true exclusion keywords.

### Solution
**File: `crew_core/utils/keyword_filter_utility.py`**
- Modified `calculate_keyword_score`:
  - Heavy penalty (-20) for exclusion keywords applied **only if no primary keywords are found**
  - If primary keywords **are** found, exclusion penalty applied **only if exclusion keyword is in title** (not location)
  - Heavy penalty (-15) if no primary keywords are found
- Modified `auto_filter_database()`:
  - Less aggressive filtering rules
  - Remove if `exclusion_found` AND `score < 0` (exclusion keywords + no relevant keywords)
  - Remove if `score < -10` (very negative, indicating no primary keywords)
  - Events with `score < 0` but `score >= -10` (low relevance but some) are now **kept**

**Refined Logic:**
```python
# Check primary keywords first (must include at least one)
if primary_matches == 0:
    # Apply exclusion penalties only when no primary keywords found
    for keyword in self.exclusion_keywords:
        if keyword in title_lower or keyword in location_lower:
            score -= 20
    score -= 15  # Heavy penalty for no primary keywords
else:
    # If primary keywords found, only penalize exclusion words in title
    for keyword in self.exclusion_keywords:
        if keyword in title_lower:  # Only penalize if in title
            score -= 20
```

---

## 6. Pull from Storage Utility Creation

### Problem
After weekly separation, all events with future dates were moved to `storage_events.db`, leaving `temp_events.db` empty for subsequent processing steps (LLM scoring, migration).

### Solution
**New File: `crew_core/utils/pull_db_utility.py`**
- Created `pull_focus_week_from_storage()` function to pull events relevant to "focus week" (next 7 days) back from storage
- Implemented safe schema handling for `temp_events.db`:
  - Check if table exists and what columns it has
  - Add missing `keyword_score` column using `ALTER TABLE ADD COLUMN` if needed
  - Create new table with full schema if none exists
- Added deduplication during pull:
  - Check if event already exists in `temp_events.db` before inserting
  - Prevent duplicates based on `title`, `normalized_date`, and `platform`
- Implemented safe merging strategy:
  - **Removed** `DELETE FROM events` statement that was wiping out existing data
  - Events from storage are merged with existing events in temp database
  - Reports `inserted_count` and `duplicates_skipped`
- Added `get_storage_summary()` to provide counts of events in storage by timeframe

**Key Safety Features:**
```python
# DON'T clear existing events - merge with them instead
print("🔄 Merging focus week events with existing temp events")

# Check if event already exists in temp (avoid duplicates)
temp_cursor.execute("""
    SELECT id FROM events 
    WHERE title = ? AND normalized_date = ? AND platform = ?
""", (title, normalized_date, platform))

if not temp_cursor.fetchone():
    # Insert new event
    temp_cursor.execute("""
        INSERT INTO events (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type, keyword_score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data, event_type, keyword_score))
    inserted_count += 1
else:
    duplicates_skipped += 1
```

---

## 7. LLM Scoring Integration

### Problem
LLM scoring results were not being persisted to `weekly_events.db`, causing the digest generator to find 0 events.

### Solution
**File: `crew_core/workflows/events/llm_scoring_workflow.py`**
- Added `save_scoring_results_to_db(scored_events)` function to save LLM scores and reasoning back to `weekly_events.db`
- Function updates existing records based on `title` and `url`
- Modified `run_llm_scoring_workflow` to call `save_scoring_results_to_db` after `crew.kickoff()`
- Removed `get_focus_week_events` from this file (events now pulled into `temp_events.db` by `pull_db_utility.py`)

**New Function:**
```python
def save_scoring_results_to_db(scored_events):
    """Save LLM scoring results back to weekly_events.db"""
    # Update events with their scores and reasoning
    for event_data in scored_events:
        if isinstance(event_data, dict):
            title = event_data.get('title', '')
            score = event_data.get('score', 0)
            reasoning = event_data.get('reasoning', '')
            url = event_data.get('url', '')
            
            if title and score:
                cursor.execute("""
                    UPDATE events 
                    SET scoring = ?, reasoning = ?
                    WHERE title = ? AND url = ?
                """, (score, reasoning, title, url))
```

---

## 8. Digest Generator Path Fix

### Problem
Digest generator was looking for `weekly_events.db` in wrong location, leading to 0 events found.

### Solution
**File: `crew_core/workflows/events/digest_generator.py`**
- Updated `__init__` to use absolute paths for `self.weekly_db_path` and `self.temp_db_path`
- Paths now derived from `project_root` and match `migration_utility.py`'s path resolution
- Added debug prints for path verification
- Modified `get_conference_events()` to retrieve conference events for **next 2 quarters (180 days)** from today's date using dynamic date calculation

**Path Fix:**
```python
# Before: Hardcoded relative paths
self.weekly_db_path = "DBs/Databases/events/weekly_events.db"

# After: Absolute paths from project root
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
self.weekly_db_path = os.path.join(project_root, "crew_core", "data", "weekly_events.db")
```

---

## 9. ScrapeGraph LLM Optimization

### Problem
ScrapeGraph was using DeepSeek LLM which was slower than desired for web scraping operations.

### Solution
**File: `crew_core/tools/scrapegraph_oss_tool.py`**
- Modified `_get_llm_config` to prioritize faster LLMs for scraping
- Changed priority order: `gpt-4o-mini` → `claude-3-5-sonnet-20241022` → DeepSeek
- Faster LLMs now used for initial scraping, improving workflow speed

---

## 10. User Data Source Selection

### Problem
Workflow always performed new scraping without checking if recent results were already available.

### Solution
**File: `crew_core/workflows/events/weekly_workflow.py`**
- Added `step_0_choose_data_source` and `step_1a_use_existing_results` for user data source selection
- User can choose between using existing scraped JSON data or performing new scrape
- If no existing data found, user prompted to proceed or exit instead of automatically scraping
- Handles case where no existing scraped results are available

**New Steps:**
```python
def step_0_choose_data_source(self):
    """Step 0: Let user choose between existing data or new scrape"""
    
def step_1a_use_existing_results(self):
    """Step 1a: Use existing scraped results if available"""
```

---

## 11. Workflow Order Correction (CRITICAL FIX)

### Problem
The workflow order was fundamentally flawed:
- **Before:** Events were filtered/scored (Step 5) → moved to storage (Step 6) → pulled back (Step 6b)
- **Result:** Keyword filtering happened on empty `temp_events.db`, so no events were processed

### Solution
**File: `crew_core/workflows/events/weekly_workflow.py`**
- **Moved Pull Step** from after separation to **before** keyword scoring
- **Updated all step numbers** to maintain consistency
- **Corrected workflow sequence** to ensure events are available when needed

**New Correct Order:**
```
Step 0: Choose Data Source
Step 1: Scrape Events (or use existing)
Step 1a: Transform & Save Results (if new scrape)
Step 1b: Save Scraped Events to temp_events.db

Step 2: Basic Deduplication (against all DBs + storage)
Step 3: Advanced Deduplication (within temp DB)
Step 4: Event Type Detection (conference, pitch, networking, unknown)
Step 5: Pull Focus Week from Storage ← MOVED HERE
Step 6: Keyword Scoring & Filtering (on actual events) ← NOW HAS EVENTS TO WORK WITH
Step 7: Weekly Separation (move filtered events to storage)
Step 8: LLM Scoring (on focus week events)
Step 9: Migration (to weekly_events.db + conferences)
Step 10: Cleanup (temp database)
Step 11: Digest Generation
```

**Key Change Made:**
```python
# Before: Pull happened AFTER separation (too late)
remaining_steps = [
    ("Keyword Scoring", self.step_5_score_by_keywords),        # No events to score!
    ("Separation", self.step_6_run_weekly_separation),         # Moves events to storage
    ("Pull from Storage", self.step_6b_pull_focus_week_from_storage),  # Too late!
]

# After: Pull happens BEFORE keyword scoring (correct!)
remaining_steps = [
    ("Pull from Storage", self.step_5_pull_focus_week_from_storage),   # Get events first
    ("Keyword Scoring", self.step_6_score_by_keywords),                # Now has events to score!
    ("Separation", self.step_7_run_weekly_separation),                 # Move filtered events
]
```

---

## 12. Method Renaming for Consistency

### Problem
After reordering steps, method names didn't match step numbers, causing linter errors.

### Solution
**File: `crew_core/workflows/events/weekly_workflow.py`**
- Renamed methods to match new step numbers:
  - `step_5_score_by_keywords` → `step_6_score_by_keywords`
  - `step_6_run_weekly_separation` → `step_7_run_weekly_separation`
  - `step_7_run_llm_scoring` → `step_8_run_llm_scoring`
  - `step_6b_pull_focus_week_from_storage` → `step_5_pull_focus_week_from_storage`

---

## 13. Import Cleanup

### Problem
Unused imports were causing linter warnings and potential confusion.

### Solution
**File: `crew_core/workflows/events/weekly_workflow.py`**
- Removed unused import: `from datetime import timedelta`
- Removed unused import: `from crew_core.utils.weekly_separation_utility import get_focus_week_events`

---

## Final Workflow State

### ✅ What Now Works:
1. **Complete Data Flow**: Events flow through all steps without data loss
2. **Proper Deduplication**: Events checked against all databases including storage
3. **Safe Storage Operations**: No duplicate events, safe schema updates
4. **Correct Processing Order**: Events available when needed for filtering/scoring
5. **Persistent Scoring**: LLM results saved back to databases
6. **Path Consistency**: All utilities use absolute paths from project root
7. **User Control**: Choice between existing data and new scraping

### 🔄 Data Flow:
```
Scrape → Temp DB → Basic Dedupe → Advanced Dedupe → Event Types → 
Pull from Storage → Keyword Filter → Separation → LLM Score → 
Migration → Cleanup → Digest
```

### 🎯 Key Achievement:
The workflow now maintains a continuous flow of events through all processing steps, with proper deduplication, filtering, and scoring, resulting in a complete and functional weekly events curation system.

---

## Testing Status
- ✅ Pull utility tested and working
- ✅ Storage deduplication implemented
- ✅ Path resolution fixed
- ✅ Keyword filtering refined
- ✅ Workflow order corrected
- 🔄 Full end-to-end workflow testing pending

**Next Step:** Run the complete workflow to validate all fixes work together seamlessly.
