#!/usr/bin/env python3

import os
from dotenv import load_dotenv
from crewai import Agent, Task, Crew
from langchain_openai import ChatOpenAI
from crew_core.serpapi_tool import SerpAPISearchTool
from crew_core.robust_firecrawl_tool import RobustFirecrawlTool

load_dotenv()

# 🔍 Focused queries - 3 high-value sites only
SITE_SPECIFIC_QUERIES = [
    ("marsdd.com", "startup fintech scaling events"),
    ("eventbrite.com", "startup founder Toronto events"),
    ("lu.ma", "startup founder Toronto events"),
]

def create_event_search_crew():
    if not os.getenv("SERPAPI_API_KEY"):
        print("❌ SERPAPI_API_KEY not set")
        return None
    
    if not os.getenv("FIRECRAWL_API_KEY"):
        print("❌ FIRECRAWL_API_KEY not set")
        return None

    print("✅ Creating focused 5-agent event search crew")
    print(f"📊 Site-specific queries: {len(SITE_SPECIFIC_QUERIES)}")
    print("🎯 Focus: MaRS, Eventbrite, Lu.ma only")

    # 🔧 Tools
    llm = ChatOpenAI()
    serp_tool = SerpAPISearchTool()
    
    # Use the robust Firecrawl tool with better error handling
    firecrawl_tool = RobustFirecrawlTool(
        config={
            "formats": ["markdown"],
            "onlyMainContent": True,
            "waitFor": 2000,  # Wait for JS to load
            "includeTags": ["h1", "h2", "h3", "p", "div", "span"],  # Include relevant tags
        }
    )

    # 🔧 Agents
    broad_searcher = Agent(
        role="Broad Event Searcher",
        goal="Search for events using AI, Innovation, Fintech, and Startup terms",
        backstory="Expert at finding events across the web using focused search terms. You extract clean URLs for events.",
        verbose=True,
        tools=[serp_tool],
        llm=llm
    )

    site_searcher = Agent(
        role="Site-Specific Searcher",
        goal="Discover event URLs from the 3 specified high-value startup platforms",
        backstory="Expert in finding event URLs from MaRS, Eventbrite, and Lu.ma. You focus on extracting clean URLs that can be scraped for detailed event information.",
        verbose=True,
        tools=[serp_tool],
        llm=llm
    )

    url_collector = Agent(
        role="URL Collection Manager",
        goal="Collect and consolidate all discovered URLs from broad and site-specific searches",
        backstory="You are responsible for gathering all event URLs and preparing a comprehensive list for the scraper.",
        verbose=True,
        tools=[],
        llm=llm
    )

    url_filter = Agent(
        role="URL Pattern Filter",
        goal="Filter URLs using pattern matching and remove duplicates",
        backstory="Expert at identifying event URLs and removing non-event pages and duplicates.",
        verbose=True,
        tools=[],
        llm=llm
    )

    title_filter = Agent(
        role="Title Keyword Filter",
        goal="Filter URLs based on title keywords and relevance",
        backstory="Expert at evaluating event titles for relevance and filtering out non-events.",
        verbose=True,
        tools=[],
        llm=llm
    )

    url_reviewer = Agent(
        role="URL Manual Reviewer",
        goal="Review remaining URLs for final scraping candidates",
        backstory="Expert at evaluating URL quality and relevance for event scraping.",
        verbose=True,
        tools=[],
        llm=llm
    )

    scraper = Agent(
        role="Event Page Scraper",
        goal="Extract detailed event metadata from discovered URLs with robust error handling",
        backstory="You are an expert at extracting structured event information from web pages. You handle scraping failures gracefully and continue processing other URLs even if some fail. You use retry logic and different scraping strategies to maximize success.",
        verbose=True,
        tools=[firecrawl_tool],
        llm=llm
    )

    scorer = Agent(
        role="Event Quality Evaluator",
        goal="Score and filter events using the provided rubric",
        backstory="Expert at evaluating event quality and relevance for consultants. You apply scoring criteria and deduplicate events.",
        verbose=True,
        tools=[],
        llm=llm
    )

    manager = Agent(
        role="Event Aggregation Manager",
        goal="Format final event results for distribution",
        backstory="You format the final list of high-quality events for distribution.",
        verbose=True,
        tools=[],
        llm=llm
    )

    # 🧠 Tasks — Broad Search Phase
    import json
    with open('crew_core/ai_event_search_terms.json', 'r') as f:
        search_terms = json.load(f)
    
    broad_tasks = [
        Task(
            description=f"""Search for events using these terms: {terms}
- gl=ca, hl=en
- Date: July 2025 onwards
- Return: list of event URLs with brief titles""",
            agent=broad_searcher,
            expected_output="List of event URLs from broad search"
        ) for cluster_name, terms in search_terms.items()
    ]

    # 🧠 Tasks — Site-Specific Search Phase
    site_tasks = [
        Task(
            description=f"""Use SerpAPI to search for events using:
- site:{domain} "{query}"
- gl=ca, hl=en
- Date: July 2025 onwards
- Return: list of event URLs with brief titles""",
            agent=site_searcher,
            expected_output="List of event URLs from site-specific search"
        ) for domain, query in SITE_SPECIFIC_QUERIES
    ]

    # 🧠 URL Collection Phase
    collection_task = Task(
        description="""Collect and consolidate all event URLs from broad and site-specific searches:
1. Gather URLs from all search results
2. Remove any duplicate URLs
3. Create a comprehensive list of unique event URLs
4. Log: Total URLs collected and breakdown by source

Expected input: Results from broad and site-specific search tasks
Expected output: Consolidated list of all unique event URLs with logging""",
        agent=url_collector,
        expected_output="Comprehensive list of all unique event URLs with logging"
    )

    # 🧠 URL Pattern Filtering Phase
    pattern_filter_task = Task(
        description="""Filter URLs using pattern matching:
1. Keep only URLs with event patterns:
   - Eventbrite: URLs containing '/e/' (event pages)
   - Lu.ma: URLs with event-like patterns
   - MaRS: Event page patterns
2. Remove obvious non-event URLs
3. Remove duplicates
4. Log: URLs removed and reasons

Expected input: Consolidated list of URLs
Expected output: Pattern-filtered list of URLs with logging""",
        agent=url_filter,
        expected_output="Pattern-filtered list of URLs with logging"
    )

    # 🧠 Title Keyword Filtering Phase
    title_filter_task = Task(
        description="""Filter URLs based on title keywords:
1. Extract titles from search results
2. Keep URLs with event keywords: conference, meetup, workshop, event, summit
3. Keep URLs with date patterns: July, August, 2025
4. Keep URLs with location: Toronto, GTA
5. Remove obvious non-events
6. Log: URLs removed and reasons

Expected input: Pattern-filtered list of URLs
Expected output: Title-filtered list of URLs with logging""",
        agent=title_filter,
        expected_output="Title-filtered list of URLs with logging"
    )

    # 🧠 Manual Review Phase
    review_task = Task(
        description="""Review remaining URLs for final scraping candidates:
1. Evaluate each URL for relevance and quality
2. Keep only high-quality event URLs
3. Prioritize for scraping
4. Log: Final URLs selected and reasons

Expected input: Title-filtered list of URLs
Expected output: Final list of URLs to scrape with logging""",
        agent=url_reviewer,
        expected_output="Final list of URLs to scrape with logging"
    )

    # 🧠 Batch Scraping Phase
    scrape_task = Task(
        description="""Scrape URLs in batches of 5-10:
1. Process URLs in small batches to control costs
2. Use the robust Firecrawl tool to scrape each URL
3. Extract structured event data: title, date, time, venue, price, registration link, description
4. After each batch, evaluate if we have enough quality events
5. Stop early if we have 30+ quality events
6. Log: Scraping results, failures, and batch progress""",
        agent=scraper,
        expected_output="Structured event metadata from batch scraping with logging"
    )

    # 🧠 Scoring Phase
    with open('crew_core/event_scoring_rubric.json', 'r') as f:
        rubric = json.load(f)
    
    scoring_task = Task(
        description=f"""Score and filter events using this rubric: {rubric}
1. Apply scoring criteria to all events
2. Remove events before July 19th, 2025
3. Deduplicate similar events
4. Return top 30 highest-scoring events
5. Log: Scoring decisions, filtered events, and reasons""",
        agent=scorer,
        expected_output="Top 30 high-quality, scored, deduplicated events with logging"
    )

    # 🧠 Aggregation Phase
    manager_task = Task(
        description="""Format the final top 30 events for distribution:
1. Format each event as: title, date, time, venue, price, registration_link, description, source
2. Ensure all events are properly formatted and ready for distribution
3. Include summary of filtering and scoring results""",
        agent=manager,
        expected_output="Final formatted list of top 30 high-quality events with summary"
    )

    all_tasks = [*broad_tasks, *site_tasks, collection_task, pattern_filter_task, title_filter_task, review_task, scrape_task, scoring_task, manager_task]
    print(f"📋 Total tasks created: {len(all_tasks)}")

    crew = Crew(
        agents=[broad_searcher, site_searcher, url_collector, url_filter, title_filter, url_reviewer, scraper, scorer, manager],
        tasks=all_tasks,
        verbose=True
    )

    return crew

def main():
    print("🚀 Running Enhanced GTA Event Search")
    print("=" * 60)
    print("Broad Searcher → Site Searcher → URL Collector → Pattern Filter → Title Filter → Manual Review → Batch Scraper → Scorer → Manager")
    print("🎯 Target: Top 30 high-quality events for consultants")
    print("🛡️  Hybrid filtering + batch processing with comprehensive logging")
    print("=" * 60)
    
    crew = create_event_search_crew()
    if not crew:
        return
    
    print("⚡ Running focused 9-agent crew...")
    result = crew.kickoff()
    
    print("\n📊 FINAL RESULT")
    print("=" * 30)
    print(result)

if __name__ == "__main__":
    main() 