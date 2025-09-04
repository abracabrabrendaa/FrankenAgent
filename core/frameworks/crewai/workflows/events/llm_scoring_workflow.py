#!/usr/bin/env python3
"""
LLM Scoring Workflow for Focus Week Events
Uses CrewAI with OpenAI 4o Mini to score events using event_scoring_rubric.json
"""

import sqlite3
import json
import os
from crewai import Agent, Task, Crew
from dotenv import load_dotenv

load_dotenv()

def get_focus_week_events():
    """Get events for LLM scoring from temp_events.db"""
    
    # Get absolute paths from project root
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    
    temp_db_path = os.path.join(project_root, "crew_core", "data", "temp_events.db")
    
    if not os.path.exists(temp_db_path):
        print(f"❌ Temp database not found: {temp_db_path}")
        return []
    
    # Calculate focus week cutoff (next 7 days)
    from datetime import datetime, timedelta
    today = datetime.now()
    focus_cutoff = today + timedelta(weeks=1)
    focus_cutoff_str = focus_cutoff.strftime('%Y-%m-%d')
    today_str = today.strftime('%Y-%m-%d')
    
    with sqlite3.connect(temp_db_path) as conn:
        cursor = conn.cursor()
        
        # Get events within focus week (today to 7 days ahead)
        cursor.execute("""
            SELECT id, title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data 
            FROM events 
            WHERE normalized_date >= ? AND normalized_date <= ? 
            ORDER BY normalized_date, title
        """, (today_str, focus_cutoff_str))
        
        focus_events = cursor.fetchall()
        
        print(f"🎯 FOCUS WEEK EVENTS ({today_str} to {focus_cutoff_str}): {len(focus_events)} events")
        
        return focus_events

def create_scoring_crew():
    """Create CrewAI crew for event scoring"""
    
    # Check for OpenAI API key
    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key:
        print("❌ OPENAI_API_KEY not found in environment variables")
        print("Please set OPENAI_API_KEY in your .env file or environment")
        return None, None
    
    print(f"✅ Using OpenAI API key: {openai_key[:10]}...")
    
    # Use CrewAI's LLM class with DeepSeek configuration
    from crewai import LLM
    
    llm = LLM(
        api_key=openai_key,
        model="gpt-4o-mini",
        temperature=0.1,  # Low temperature for consistent scoring
        max_tokens=4000
    )
    
    print("🤖 Creating CrewAI Event Scoring Crew with OpenAI 4o Mini")
    
    # Event Scorer Agent
    event_scorer = Agent(
        role="Event Quality Scorer",
        goal="Score events using the provided rubric and identify the highest quality events",
        backstory="""You are an expert at evaluating business and tech events in the Toronto/GTA area for your employer, a consultant for entrepreneurs, founders, and corporate executives. 
        You understand what makes an event valuable for your employer who is looking to grow their network and meet potential investors, partners, and customers.
        You can quickly assess event quality, relevance, and business value using structured criteria.
        """,
        verbose=True,
        llm=llm
    )
    
    # Event Analyzer Agent  
    event_analyzer = Agent(
        role="Event Analysis & Ranking Specialist",
        goal="Analyze scored events and create top 5 recommendations with backup options",
        backstory="""You are an expert at analyzing event quality and creating actionable recommendations.
        You can identify the best events for your employer, a consultant for entrepreneurs, founders, and corporate executives
        , and create clear, compelling summaries
        that help people make informed decisions about which events to attend.""",
        verbose=True,
        llm=llm
    )
    
    return event_scorer, event_analyzer

def create_scoring_tasks(event_scorer, event_analyzer, events_data):
    """Create tasks for the scoring workflow"""
    
    # Load scoring rubric
    with open('crew_core/utils/event_scoring_rubric.json', 'r') as f:
        rubric = json.load(f)
    
    # Format events for scoring
    events_text = ""
    for i, event in enumerate(events_data, 1):
        event_id, title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data = event
        
        events_text += f"""
EVENT {i}:
- Title: {title}
- Date: {date} (Normalized: {normalized_date})
- Time: {time}
- Location: {location}
- Platform: {platform}
- Price: {price}
- URL: {event_url}
- Raw Data: {raw_data[:200]}{'...' if len(raw_data) > 200 else ''}
"""
    
    # Task 1: Score Events
    scoring_task = Task(
        description=f"""Score UP TO 10 events from the temp database using this rubric:

{json.dumps(rubric, indent=2)}

SCORING INSTRUCTIONS:
1. Rate each event from 1-10 based on the rubric criteria
2. Consider: relevance to Toronto/GTA business/tech ecosystem, quality, timeliness, completeness
3. Apply quick decision rules: 7-10=include, 4-6=review, 1-3=skip
4. Watch for red flags: past events, spam, missing details, no business relevance
5. Provide reasoning for each score

EVENTS TO SCORE:
{events_text}

IMPORTANT: Return ONLY a valid JSON array with this exact format:
[
  {{
    "event_id": 1,
    "title": "Event Title",
    "score": 8,
    "reasoning": "Clear explanation of why this score was given",
    "url": "event_url_here"
  }}
]

Do not include any other text, just the JSON array. Each event must have event_id, title, score, reasoning, and url fields.""",
        agent=event_scorer,
        expected_output="JSON array with scored events from the temp database only, each containing event_id, title, score, reasoning, and url fields."
    )
    
    # Task 2: Analyze and Rank
    analysis_task = Task(
        description=f"""Analyze the scored events above and create final recommendations:

IMPORTANT: Only work with the events that were actually scored above. Do not invent or add any new events.

1. Review the scored events from the previous task
2. Select TOP EVENTS (scores 7-10) for immediate recommendation
3. Select BACKUP EVENTS (scores 4-6) from the same scored list for review
4. Provide clear reasoning for each selection

Format your response as:
- TOP EVENTS: [list with title, date, score, reasoning, URL] - only events scored 7-10
- BACKUP EVENTS: [list with title, date, score, reasoning, URL] - only events scored 4-6 from the same scored list
- WEEKLY SUMMARY: [overview of event quality and themes]

Focus on events that provide real value for entrepreneurs, founders, and tech professionals.
DO NOT create any new events - only analyze the events that were actually scored above.""",
        agent=event_analyzer,
        expected_output="Analysis of scored events only, with top events (7-10) and backup events (4-6) from the same scored list. No new events."
    )
    
    return [scoring_task, analysis_task]

def save_scoring_results_to_db(scored_events):
    """Save LLM scoring results back to weekly_events.db"""
    
    # Get absolute paths from project root
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    
    # Use production database location
    weekly_db_path = os.path.join(project_root, "DBs", "Databases", "events", "weekly_events.db")
    
    if not os.path.exists(weekly_db_path):
        print(f"❌ Weekly events database not found: {weekly_db_path}")
        return False
    
    try:
        with sqlite3.connect(weekly_db_path) as conn:
            cursor = conn.cursor()
            
            # First, check what schema we actually have
            cursor.execute("PRAGMA table_info(events)")
            columns = [col[1] for col in cursor.fetchall()]
            print(f"📋 Database schema columns: {columns}")
            
            # Check if we have the required columns
            has_scoring = 'scoring' in columns
            has_reasoning = 'reasoning' in columns
            
            if not has_scoring:
                print("🔧 Adding missing 'scoring' column to weekly_events.db")
                cursor.execute("ALTER TABLE events ADD COLUMN scoring INTEGER DEFAULT 0")
            
            if not has_reasoning:
                print("🔧 Adding missing 'reasoning' column to weekly_events.db")
                cursor.execute("ALTER TABLE events ADD COLUMN reasoning TEXT")
            
            # Import json for parsing
            import json
            
            # Handle CrewOutput objects (CrewAI's output format)
            if hasattr(scored_events, '__class__') and 'CrewOutput' in str(scored_events.__class__):
                print(f"📝 Processing CrewOutput object...")
                # Extract the actual content from CrewOutput
                try:
                    # Try to get the raw output
                    if hasattr(scored_events, 'raw'):
                        content = scored_events.raw
                    elif hasattr(scored_events, 'output'):
                        content = scored_events.output
                    elif hasattr(scored_events, 'result'):
                        content = scored_events.result
                    else:
                        content = str(scored_events)
                    
                    print(f"📝 CrewOutput content: {content[:200]}...")
                    
                    # First try to parse as JSON (the new expected format)
                    try:
                        # Look for JSON content in the output
                        json_start = content.find('[')
                        json_end = content.rfind(']') + 1
                        
                        if json_start != -1 and json_end != -1:
                            json_content = content[json_start:json_end]
                            events_data = json.loads(json_content)
                            
                            print(f"🔍 Found {len(events_data)} scored events in JSON format")
                            
                            if events_data:
                                updated_count = 0
                                for event_data in events_data:
                                    title = event_data.get('title', '')
                                    score = event_data.get('score', 0)
                                    reasoning = event_data.get('reasoning', '')
                                    url = event_data.get('url', '')
                                    
                                    if title and score:
                                        print(f"📊 Processing JSON event: {title} (Score: {score})")
                                        
                                        # Try to find and update the event in the database
                                        cursor.execute("""
                                            UPDATE events 
                                            SET scoring = ?, reasoning = ?
                                            WHERE title LIKE ?
                                        """, (score, reasoning, f"%{title}%"))
                                        
                                        if cursor.rowcount > 0:
                                            updated_count += 1
                                            print(f"✅ Updated event: {title}")
                                        else:
                                            print(f"⚠️  No match found for: {title}")
                                
                                conn.commit()
                                print(f"✅ Updated {updated_count} events with LLM scoring data")
                                return True
                            else:
                                print("⚠️  No events found in JSON data")
                                return False
                                
                    except (json.JSONDecodeError, ValueError) as e:
                        print(f"⚠️  JSON parsing failed: {e}")
                        print("🔄 Falling back to text parsing...")
                    
                    # Fallback to text parsing if JSON fails
                    # Parse the content to extract scoring information
                    import re
                    
                    # Look for event patterns in the output - match the actual CrewAI format
                    # Pattern: Event title in bold, then score and reasoning
                    event_pattern = r'\*\*([^*]+)\*\*\s*\n\s*-\s*\*\*Date:\*\*\s*([^\n]+)\s*\n\s*-\s*\*\*Score:\*\*\s*(\d+)\s*\n\s*-\s*\*\*Reasoning:\*\*\s*([^\n]+)'
                    events_found = re.findall(event_pattern, content)
                    
                    print(f"🔍 Found {len(events_found)} scored events in CrewOutput text")
                    
                    if events_found:
                        updated_count = 0
                        for title, date, score, reasoning in events_found:
                            # Clean up the data
                            title = title.strip()
                            score = int(score)
                            reasoning = reasoning.strip()
                            
                            print(f"📊 Processing: {title} (Score: {score})")
                            
                            # Try to find and update the event in the database
                            # Use title matching since that's what we have
                            cursor.execute("""
                                UPDATE events 
                                SET scoring = ?, reasoning = ?
                                WHERE title LIKE ?
                            """, (score, reasoning, f"%{title}%"))
                            
                            if cursor.rowcount > 0:
                                updated_count += 1
                                print(f"✅ Updated event: {title}")
                            else:
                                print(f"⚠️  No match found for: {title}")
                        
                        conn.commit()
                        print(f"✅ Updated {updated_count} events with LLM scoring data")
                        return True
                    else:
                        print("⚠️  No scored events found in CrewOutput content")
                        # Let's debug what the content actually looks like
                        print(f"🔍 Content preview for debugging:")
                        print(content[:1000])
                        return False
                        
                except Exception as e:
                    print(f"❌ Error processing CrewOutput: {e}")
                    return False
            
            # Parse the CrewAI output (it's typically a string that needs parsing)
            elif isinstance(scored_events, str):
                print(f"📝 Parsing CrewAI output: {scored_events[:200]}...")
                # Try to extract scoring information from the text output
                # This is a simplified parser - you might need to enhance it based on actual output
                import re
                
                # Look for patterns like "Score: X" or "Rating: X"
                score_pattern = r'[Ss]core[:\s]*(\d+)'
                scores = re.findall(score_pattern, scored_events)
                
                # Look for event titles (this is a basic approach)
                title_pattern = r'EVENT \d+:\s*\n- Title: ([^\n]+)'
                titles = re.findall(title_pattern, scored_events)
                
                print(f"🔍 Extracted {len(scores)} scores and {len(titles)} titles from output")
                
                # For now, just log what we found
                if scores and titles:
                    print(f"📊 Found scores: {scores}")
                    print(f"📊 Found titles: {titles[:3]}...")  # Show first 3
                
                # TODO: Implement proper parsing based on actual CrewAI output format
                print("⚠️  Need to implement proper parsing of CrewAI output format")
                return False
            
            # If it's already a list/dict structure
            elif isinstance(scored_events, (list, dict)):
                print(f"📊 Processing structured scoring data: {type(scored_events)}")
                # Process structured data
                updated_count = 0
                for event_data in scored_events if isinstance(scored_events, list) else [scored_events]:
                    if isinstance(event_data, dict):
                        title = event_data.get('title', '')
                        score = event_data.get('score', 0)
                        reasoning = event_data.get('reasoning', '')
                        url = event_data.get('url', '')
                        
                        if title and score:
                            # Update the event with scoring data
                            cursor.execute("""
                                UPDATE events 
                                SET scoring = ?, reasoning = ?
                                WHERE title = ? AND url = ?
                            """, (score, reasoning, title, url))
                            
                            if cursor.rowcount > 0:
                                updated_count += 1
                
                conn.commit()
                print(f"✅ Updated {updated_count} events with LLM scoring data")
                return True
            
            else:
                print(f"⚠️  Unexpected scoring data format: {type(scored_events)}")
                return False
            
    except Exception as e:
        print(f"❌ Error saving scoring results: {e}")
        return False

def run_llm_scoring_workflow():
    """Run the complete LLM scoring workflow"""
    
    print("🎯 LLM SCORING WORKFLOW")
    print("=" * 50)
    
    # Get focus week events
    events = get_focus_week_events()
    
    if not events:
        print("❌ No focus week events found for scoring")
        return None
    
    print(f"📊 Found {len(events)} events for LLM scoring")
    
    # Create crew and tasks
    event_scorer, event_analyzer = create_scoring_crew()
    if event_scorer is None or event_analyzer is None:
        print("❌ CrewAI crew could not be created. Exiting workflow.")
        return None

    tasks = create_scoring_tasks(event_scorer, event_analyzer, events)
    
    # Create and run crew
    crew = Crew(
        agents=[event_scorer, event_analyzer],
        tasks=tasks,
        verbose=True
    )
    
    print("🚀 Starting LLM scoring with OpenAI 4o Mini...")
    result = crew.kickoff()
    
    print("✅ LLM scoring complete!")
    print(f"\n📋 RESULT TYPE: {type(result)}")
    print(f"📋 RESULT LENGTH: {len(str(result)) if result else 0} characters")
    
    if result:
        print(f"\n📋 RESULT PREVIEW:")
        result_str = str(result)
        print(result_str[:500] + "..." if len(result_str) > 500 else result_str)
    
    # Save scoring results back to database
    if result:
        print("\n💾 Saving scoring results to database...")
        success = save_scoring_results_to_db(result)
        if success:
            print("✅ Scoring results saved successfully")
        else:
            print("⚠️  Scoring results could not be saved - check logs above")
    else:
        print("❌ No scoring results to save")
    
    return result

if __name__ == "__main__":
    run_llm_scoring_workflow() 