#!/usr/bin/env python3
"""
LLM Scoring Workflow for Focus Week Events
Uses CrewAI with DeepSeek to score events using event_scoring_rubric.json
"""

import sqlite3
import json
import os
from datetime import datetime
from crewai import Agent, Task, Crew
from dotenv import load_dotenv

load_dotenv()

def get_focus_week_events():
    """Get events for LLM scoring from temp_events.db"""
    
    temp_db_path = "crew_core/data/temp_events.db"
    
    if not os.path.exists(temp_db_path):
        print(f"❌ Temp database not found: {temp_db_path}")
        return []
    
    # Calculate focus week cutoff (next 7 days)
    from datetime import datetime, timedelta
    today = datetime.now()
    focus_cutoff = today + timedelta(weeks=1)
    focus_cutoff_str = focus_cutoff.strftime('%Y-%m-%d')
    
    with sqlite3.connect(temp_db_path) as conn:
        cursor = conn.cursor()
        
        # Get events within focus week
        cursor.execute("""
            SELECT id, title, date, normalized_date, time, location, event_url, price, platform, source_url, raw_data 
            FROM events 
            WHERE normalized_date <= ? 
            ORDER BY normalized_date, title
        """, (focus_cutoff_str,))
        
        focus_events = cursor.fetchall()
        
        print(f"🎯 FOCUS WEEK EVENTS (≤{focus_cutoff_str}): {len(focus_events)} events")
        
        return focus_events

def create_scoring_crew():
    """Create CrewAI crew for event scoring"""
    
    # Check for DeepSeek API key
    deepseek_key = os.getenv("DEEPSEEK_API_KEY")
    if not deepseek_key:
        print("❌ DEEPSEEK_API_KEY not found in environment variables")
        print("Please set DEEPSEEK_API_KEY in your .env file or environment")
        return None, None
    
    print(f"✅ Using DeepSeek API key: {deepseek_key[:10]}...")
    
    # Use CrewAI's LLM class with DeepSeek configuration
    from crewai import LLM
    
    llm = LLM(
        provider="openai",
        api_key=deepseek_key,
        base_url="https://api.deepseek.com/v1",
        model="deepseek-chat",
        temperature=0.1,  # Low temperature for consistent scoring
        max_tokens=4000
    )
    
    print("🤖 Creating CrewAI Event Scoring Crew with DeepSeek")
    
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
    with open('event_scoring_rubric.json', 'r') as f:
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
        description=f"""Score each of the following {len(events_data)} events using this rubric:

{json.dumps(rubric, indent=2)}

SCORING INSTRUCTIONS:
1. Rate each event from 1-10 based on the rubric criteria
2. Consider: relevance to Toronto/GTA business/tech ecosystem, quality, timeliness, completeness
3. Apply quick decision rules: 7-10=include, 4-6=review, 1-3=skip
4. Watch for red flags: past events, spam, missing details, no business relevance
5. Provide reasoning for each score

EVENTS TO SCORE:
{events_text}

Return: JSON format with each event scored and reasoning provided.
""",
        agent=event_scorer,
        expected_output="JSON with scored event, with the title, date, score, and reasoning, URL."
    )
    
    # Task 2: Analyze and Rank
    analysis_task = Task(
        description=f"""Analyze the scored events and create final recommendations:

1. Review all scored events (7-10 scores)
2. Select TOP 5 EVENTS for immediate recommendation
3. Select 5 BACKUP EVENTS (high quality alternatives)
4. Provide clear reasoning for each selection

Format your response as:
- TOP 5 EVENTS: [list with title, date, score, reasoning, URL]
- BACKUP EVENTS: [list with title, date, score, reasoning, URL]  
- WEEKLY SUMMARY: [overview of event quality and themes]

Focus on events that provide real value for entrepreneurs, founders, and tech professionals.""",
        agent=event_analyzer,
        expected_output="Structured recommendations with top 5 events, backups, and conference digest"
    )
    
    return [scoring_task, analysis_task]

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
    
    print("🚀 Starting LLM scoring with DeepSeek...")
    result = crew.kickoff()
    
    print("✅ LLM scoring complete!")
    print("\n📋 RESULTS:")
    print(result)
    
    return result

if __name__ == "__main__":
    run_llm_scoring_workflow() 