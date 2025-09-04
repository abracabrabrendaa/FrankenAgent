#!/usr/bin/env python3

import os
import json
import re
from dotenv import load_dotenv
from crewai import Agent, Task, Crew, Process
from langchain_openai import ChatOpenAI
from crew_core.serper_tool import SerperDevTool
from crew_core.scrapegraph_tool import ScrapegraphScrapeTool
from crew_core.crewai_logging_capture import CrewAILoggingCapture

load_dotenv()

# Removed create_logged_agent wrapper to simplify agent creation and eliminate potential interference

def create_enhanced_search_baseline():
    if not os.getenv("SERPER_API_KEY"):
        print("❌ SERPER_API_KEY not set")
        return None

    # Removed ScrapeGraphAI requirement for now

    print("✅ Creating Enhanced Search Baseline Workflow")
    print("🎯 Focus: 6 individual search terms with ScrapeGraphAI data enhancement")
    print("📊 Target: 15-25 high-quality networking events with detailed content extraction")

    # 🔧 Tools
    llm = ChatOpenAI()
    serp_tool = SerperDevTool(
        country="ca",  # Canada
        location="Toronto, Ontario, Canada",
        locale="en"
    )
    
    # ScrapeGraphAI tool removed for now
    
    # Use the original SerperDevTool
    filtered_serp_tool = serp_tool

    # Initialize output capture
    output_capture = CrewAILoggingCapture("enhanced_search_baseline")

    # 🔧 Agents
    broad_searcher = Agent(
        role="Networking Event Searcher",
        goal="Search for networking events using refined, location-specific terms",
        backstory="Expert at finding networking events, meetups, and founder events across the GTA. You focus on in-person networking opportunities.",
        tools=[filtered_serp_tool],
        llm=llm,
        verbose=True
    )

    url_collector = Agent(
        role="URL Collection Manager",
        goal="Collect and consolidate all discovered URLs from networking searches",
        backstory="You gather all event URLs and prepare a comprehensive list for filtering, focusing on networking events.",
        tools=[],
        llm=llm,
        verbose=True
    )

    url_filter = Agent(
        role="URL Pattern Filter",
        goal="Filter URLs using pattern matching, prioritizing networking events",
        backstory="Expert at identifying networking event URLs and removing conferences, webinars, and non-events.",
        tools=[],
        llm=llm,
        verbose=True
    )

    title_filter = Agent(
        role="Title Keyword Filter",
        goal="Filter URLs based on title keywords, prioritizing networking over conferences",
        backstory="Expert at evaluating event titles for networking relevance and filtering out conferences and webinars.",
        tools=[],
        llm=llm,
        verbose=True
    )

    # Data Enhancement Agent removed for now

    url_reviewer = Agent(
        role="Event Type Reviewer",
        goal="Review remaining URLs using simple 5-point scoring system",
        backstory="Expert at scoring events: networking (3pts), workshops (2pts), conferences (1pt), plus location and cost bonuses.",
        tools=[],
        llm=llm,
        verbose=True
    )

    analyzer = Agent(
        role="Results Analyzer",
        goal="Analyze final results and extract key metrics",
        backstory="You analyze the final list of events and extract comprehensive metrics, search term effectiveness, and performance data.",
        tools=[],
        llm=llm,
        verbose=True
    )

    formatter = Agent(
        role="Results Formatter",
        goal="Format and display all events clearly",
        backstory="You format and display ALL events found in a clear, readable format. Your job is to show every single event, not analyze them.",
        tools=[],
        llm=llm,
        verbose=True
    )

    # 🧠 Load individual search terms and simple scoring
    with open('crew_core/optimized_search_terms.json', 'r') as f:
        search_terms = json.load(f)
    
    with open('crew_core/simple_event_scoring.json', 'r') as f:
        scoring = json.load(f)
    
    # Get current date for dynamic filtering
    from datetime import datetime
    current_date = datetime.now().strftime("%B %d, %Y")
    
    # 🧠 Tasks — Individual Search Phase (6 individual searches)
    broad_tasks = [
        Task(
            description=f"""Search for networking events using this EXACT search term: "{search_term}"

INSTRUCTIONS:
- Use the search tool with EXACTLY this query: "{search_term}"
- DO NOT modify or expand the search term
- Focus on finding networking events, meetups, founder events in Toronto
- Avoid conferences, webinars, virtual events
- Look for events from {current_date} onwards

Return: List with title, date, venue, url for each event found

LOGGING: Include "Search term: {search_term}, URLs found: X, Quality estimate: Y" in your response.""",
            agent=broad_searcher,
            expected_output="List of networking event URLs with title, date, venue, url and source search term"
        ) for search_term in search_terms["individual_search_terms"]
    ]

    # 🧠 URL Collection Phase
    collection_task = Task(
        description="""Collect and consolidate all networking event URLs:
1. Gather event data from all 6 individual search results
2. Remove any duplicate URLs based on exact URL match
3. Preserve data: title, date, venue, url, source_search_term
4. Validate each event has at least title and url
5. Create a comprehensive list of unique events with source tracking

LOGGING: Include "Input URLs: X, Duplicates removed: Y, Final count: Z, Valid events: W" and "Best search terms: [list of top 3 terms by yield]" in your response.

Expected input: Results from 6 individual search tasks
Expected output: Consolidated list of all unique networking events with source tracking""",
        agent=url_collector,
        expected_output="Consolidated list of all unique networking events with source tracking"
    )

    # 🧠 URL Pattern Filtering Phase
    pattern_filter_task = Task(
        description="""Filter events using pattern matching, prioritizing networking events:
1. Keep events with networking patterns:
   - meetup, networking, founder events, coffee chat
   - Date patterns: {current_date} onwards
   - Location patterns: Toronto, GTA
2. Remove obvious non-events and conferences
3. Preserve data: title, date, venue, url, source_search_term

LOGGING: Include "Input URLs: X, Location filtered: Y, Date filtered: Z, Final count: W" in your response.

Expected input: Consolidated list of events
Expected output: Pattern-filtered list of networking events""",
        agent=url_filter,
        expected_output="Pattern-filtered list of networking events"
    )

    # 🧠 Title Keyword Filtering Phase
    title_filter_task = Task(
        description="""Filter events based on title keywords, prioritizing networking:
1. Analyze titles from event data
2. Prioritize: networking, meetup, founder events, coffee chat
3. Avoid: conference, summit, webinar, virtual
4. Classify event_type: networking, workshop, conference, meetup
5. Preserve all data

LOGGING: Include "Input URLs: X, Networking events: Y, Workshops: Z, Conferences: W" in your response.

Expected input: Pattern-filtered list of events
Expected output: Title-filtered list of networking events with event type classification""",
        agent=title_filter,
        expected_output="Title-filtered list of networking events with event type classification"
    )

    # Data Enhancement Phase removed for now

    # 🧠 Simple Scoring Review Phase
    review_task = Task(
        description=f"""Review remaining events using simple 5-point scoring: {scoring}
1. Score each event:
   - Networking events: 3 points
   - Workshops: 2 points  
   - Conferences: 1 point
   - GTA location: +1 point
   - Free events: +1 point
2. Remove events before {current_date}
3. Keep only events with score >= 2
4. Add score field to data

LOGGING: Include "Input URLs: X, Score ≥2: Y, Score ≥3: Z, Final count: W" in your response.

Expected input: Enhanced list of networking events with detailed information
Expected output: Final list of high-quality networking events with scores""",
        agent=url_reviewer,
        expected_output="Final list of high-quality networking events with scores"
    )

    # 🧠 Analysis Phase
    analysis_task = Task(
        description="""Analyze the final results and extract comprehensive metrics:
1. Count total events, networking events, workshops, conferences
2. Analyze search term effectiveness - which terms yielded the most events
3. Calculate quality distribution (score breakdown)
4. Identify top performing search terms
5. Extract performance metrics for logging

LOGGING: Include "Final events: X, Networking: Y, Workshops: Z, Conferences: W" and "Best search terms: [ranked by effectiveness]" in your response.

Expected input: Final list of high-quality networking events with scores
Expected output: Comprehensive analysis and metrics extraction""",
        agent=analyzer,
        expected_output="Comprehensive analysis and metrics extraction"
    )

    # 🧠 Formatting Phase
    format_task = Task(
        description="""Format and display ALL events clearly:
1. Display EVERY single event found with complete information
2. Format: title, date, venue, event_type, score, url, source_search_term
3. Show ALL events, not just top 3 or a subset
4. Make the output clear and readable
5. Focus on displaying events, not analyzing them

CRITICAL: Display ALL events found, not just a subset. If you find 22 events, show all 22.

Expected input: Final list of high-quality networking events with scores
Expected output: Clear, complete display of all events found""",
        agent=formatter,
        expected_output="Clear, complete display of all events found"
    )

    all_tasks = [*broad_tasks, collection_task, pattern_filter_task, title_filter_task, review_task, analysis_task, format_task]
    print(f"📋 Total tasks created: {len(all_tasks)}")

    # Get CrewAI logging configuration
    logging_config = output_capture.get_crewai_config()
    
    crew = Crew(
        agents=[broad_searcher, url_collector, url_filter, title_filter, url_reviewer, analyzer, formatter],
        tasks=all_tasks,
        process=Process.sequential,
        **logging_config
    )

    return crew, filtered_serp_tool, search_terms, output_capture

def main():
    # Initialize output capture
    output_capture = CrewAILoggingCapture("enhanced_search_baseline")
    output_capture.capture_workflow_start()
    
    print("🚀 Running Enhanced Search Baseline with Output Capture")
    print("=" * 60)
    print("Networking Searcher (6 terms) → URL Collector → Pattern Filter → Title Filter → Event Reviewer → Analyzer → Formatter")
    print("🎯 Target: 15-25 high-quality networking events with enhanced logging")
    print("🔧 NEW: Simple output capture for detailed analysis")
    print("=" * 60)
    
    result = create_enhanced_search_baseline()
    if not result:
        print("❌ Failed to create crew")
        return
    
    crew, serp_tool, search_terms, output_capture = result
    
    print("⚡ Running 6-term enhanced search baseline crew...")
    result = crew.kickoff()
    
    # Capture final result
    result_str = str(result)
    output_capture.capture_final_result(result_str)
    
    # Save all raw outputs
    output_capture.save_raw_outputs()
    
    print("\n📊 ENHANCED SEARCH BASELINE RESULTS")
    print("=" * 30)
    print(result_str)

if __name__ == "__main__":
    main() 