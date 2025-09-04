#!/usr/bin/env python3
"""
Enhanced Event Search Crew - Optimized GTA Event Discovery with ScrapeGraphAPI
Finds relevant events for entrepreneurs, founders, and tech professionals
"""

import asyncio
import time
import random
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from crewai import Crew, Task, Agent, Process
from composio_langchain import ComposioToolSet
import os
import logging

# Import our custom tools
from crew_core.safe_scrapegraph_tool import SafeScrapegraphScrapeTool

class EnhancedEventSearchCrew:
    """
    Enhanced CrewAI workflow for discovering relevant events in GTA
    Three agents: EventSearcher → EventEnricher → EventFilter
    """
    
    def __init__(self):
        self.composio_toolset = ComposioToolSet(api_key=os.getenv("COMPOSIO_API_KEY"))
        self.scrapegraph_tool = SafeScrapegraphScrapeTool()
        self.setup_logging()
        self.setup_agents()
        self.setup_crew()
    
    def setup_logging(self):
        """Setup logging for the workflow"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def setup_agents(self):
        """Create the three specialized agents"""
        
        # Agent 1: Event Searcher (Optimized)
        self.event_searcher = Agent(
            role="GTA Event Discovery Specialist",
            goal="Find relevant business, tech, and startup events using optimized search terms",
            backstory="""You are an expert at discovering high-quality business events in the GTA. 
            You use optimized search terms to find the most relevant events for entrepreneurs, 
            founders, startups, and tech professionals. You focus on platform-specific searches
            to maximize discovery.""",
            verbose=True,
            allow_delegation=False,
            tools=self.composio_toolset.get_tools()
        )
        
        # Agent 2: Event Enricher (NEW - with ScrapeGraphAPI)
        self.event_enricher = Agent(
            role="Event Data Enrichment Specialist",
            goal="Enrich event data using ScrapeGraphAPI with proper error handling",
            backstory="""You are an expert at extracting detailed event information from websites.
            You use ScrapeGraphAPI to get comprehensive event details including pricing, 
            attendee information, and full descriptions. You implement proper backoff and
            error handling to ensure reliable data extraction.""",
            verbose=True,
            allow_delegation=False,
            tools=[self.scrapegraph_tool]
        )
        
        # Agent 3: Event Filter & Distributor
        self.event_filter = Agent(
            role="Event Quality Analyst & Distributor",
            goal="Score, filter, and distribute the best events via Slack",
            backstory="""You are an expert at evaluating event quality and relevance. You can quickly
            assess which events will provide the most value for entrepreneurs and tech professionals.
            You excel at creating clear, actionable summaries and distributing them effectively.""",
            verbose=True,
            allow_delegation=False
        )
    
    def setup_crew(self):
        """Create the crew with optimized tasks"""
        
        # Task 1: Optimized Search for events (4 search terms instead of 6)
        search_task = Task(
            description="""Search for business and tech events in the GTA area using optimized search terms.
            
            OPTIMIZED SEARCH TERMS (4 total):
            1. "AI meetup Toronto July 2025" - Focus on AI/ML events
            2. "startup networking GTA in-person event Toronto July 2025" - Focus on startup events
            3. "fintech networking Toronto July 2025" - Focus on fintech events
            4. "tech founder meetup Toronto July 2025" - Focus on founder events
            
            PLATFORM-SPECIFIC SEARCHES:
            - Eventbrite: Search for "Toronto tech networking July 2025"
            - Meetup: Search for "Toronto startup meetup July 2025"
            - Luma: Search for "Toronto AI events July 2025"
            
            Search Criteria:
            - Location: Greater Toronto Area (within 75km of Toronto)
            - Date Range: July 20, 2025 onwards
            - Cost: Free to $100 maximum
            - Event Types: Networking, meetups, workshops (avoid conferences)
            
            For each event found, collect:
            - Event title and basic description
            - Date and time
            - Location and venue
            - Event URL (for enrichment)
            
            Return a list of events with basic details for enrichment.""",
            agent=self.event_searcher,
            expected_output="List of relevant events with basic details and URLs for enrichment"
        )
        
        # Task 2: Enrich events with ScrapeGraphAPI (NEW)
        enrich_task = Task(
            description="""Enrich event data using ScrapeGraphAPI with proper error handling and backoff.
            
            ENRICHMENT PROCESS:
            1. Take the list of events from the searcher
            2. For each event URL, use ScrapeGraphAPI to extract detailed information
            3. Implement exponential backoff if scraping fails
            4. Set a maximum timeout of 30 seconds per URL
            5. Skip URLs that fail after 3 retry attempts
            
            BACKOFF STRATEGY:
            - Initial delay: 1 second
            - Exponential backoff: 2s, 4s, 8s
            - Maximum retries: 3 per URL
            - Total timeout: 30 seconds per URL
            
            ENRICHMENT TARGETS:
            - Full event description
            - Pricing information
            - Attendee count/limit
            - Organizer information
            - Event categories/tags
            - Registration requirements
            
            ERROR HANDLING:
            - If ScrapeGraphAPI fails, log the error and continue with next URL
            - If rate limited, implement backoff and retry
            - If timeout occurs, skip the URL and continue
            - Always preserve the original basic data even if enrichment fails
            
            Return enriched event data with detailed information.""",
            agent=self.event_enricher,
            expected_output="Enriched list of events with detailed information from ScrapeGraphAPI"
        )
        
        # Task 3: Filter and distribute (Enhanced)
        filter_task = Task(
            description="""Analyze the enriched events and create a weekly digest.
            
            ENHANCED SCORING CRITERIA (add points for each):
            - AI/tech focus: +3 points
            - Startup/entrepreneur focus: +3 points
            - Free event: +2 points
            - Under $50: +1 point
            - Expected attendance >50: +2 points
            - Location in Toronto core: +2 points
            - M&A/fintech focus: +3 points
            - Networking component: +2 points
            - Detailed description available: +1 point
            - Pricing information available: +1 point
            - Organizer information available: +1 point
            
            FILTERING:
            - Keep only events with scores >6 points
            - Maximum 8 events in final digest
            - Prioritize events with enriched data
            
            FORMAT as a Slack message with:
            - Weekly GTA Tech Events Digest
            - Each event: Title, Date, Location, Cost, Brief description
            - Include direct links to events
            - Add calendar-friendly format
            - Note which events have enriched data
            
            Send via Slack to the configured channel.""",
            agent=self.event_filter,
            expected_output="Slack message with top filtered events sent successfully"
        )
        
        # Create crew with sequential process
        self.crew = Crew(
            agents=[self.event_searcher, self.event_enricher, self.event_filter],
            tasks=[search_task, enrich_task, filter_task],
            process=Process.sequential,
            verbose=True
        )
    
    def run(self, test_mode: bool = False) -> Dict[str, Any]:
        """Run the enhanced event search workflow"""
        
        self.logger.info("🚀 Starting Enhanced GTA Event Search Crew")
        print("=" * 60)
        
        if test_mode:
            self.logger.info("🧪 Running in TEST MODE - using mock data")
            return {"status": "test_mode", "message": "Test workflow completed"}
        
        start_time = time.time()
        
        try:
            # Execute the crew
            result = self.crew.kickoff()
            
            execution_time = time.time() - start_time
            self.logger.info(f"✅ Enhanced event search workflow completed in {execution_time:.2f} seconds")
            
            return {
                "status": "success",
                "result": result,
                "execution_time": execution_time,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            execution_time = time.time() - start_time
            self.logger.error(f"❌ Enhanced workflow failed after {execution_time:.2f} seconds: {e}")
            return {
                "status": "error",
                "error": str(e),
                "execution_time": execution_time,
                "timestamp": datetime.now().isoformat()
            }


# Test function
async def test_enhanced_event_search():
    """Test the enhanced event search crew"""
    
    # Check environment
    required_env_vars = ["COMPOSIO_API_KEY", "SCRAPEGRAPH_API_KEY"]
    missing_vars = [var for var in required_env_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
        return
    
    if not os.getenv("SLACK_BOT_TOKEN"):
        print("⚠️  SLACK_BOT_TOKEN not set - will use test mode")
    
    # Create and run crew
    crew = EnhancedEventSearchCrew()
    result = crew.run(test_mode=False)
    
    print(f"📊 Enhanced Result: {result}")


if __name__ == "__main__":
    asyncio.run(test_enhanced_event_search()) 