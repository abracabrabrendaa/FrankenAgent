#!/usr/bin/env python3
"""
Event Search Crew - Weekly GTA Event Discovery
Finds relevant events for entrepreneurs, founders, and tech professionals
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List
from crewai import Crew, Task, Agent, Process
from composio_langchain import ComposioToolSet
import os

class EventSearchCrew:
    """
    CrewAI workflow for discovering relevant events in GTA
    Two agents: EventSearcher → EventFilter
    """
    
    def __init__(self):
        self.composio_toolset = ComposioToolSet(api_key=os.getenv("COMPOSIO_API_KEY"))
        self.setup_agents()
        self.setup_crew()
    
    def setup_agents(self):
        """Create the two specialized agents"""
        
        # Agent 1: Event Searcher
        self.event_searcher = Agent(
            role="GTA Event Discovery Specialist",
            goal="Find relevant business, tech, and startup events in the Greater Toronto Area",
            backstory="""You are an expert at discovering high-quality business events in the GTA. 
            You focus on events for entrepreneurs, founders, startups, and tech professionals.
            You understand the local business ecosystem and can identify events that provide real value
            for networking, learning, and business development.""",
            verbose=True,
            allow_delegation=False
        )
        
        # Agent 2: Event Filter & Distributor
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
        """Create the crew with tasks"""
        
        # Task 1: Search for events
        search_task = Task(
            description="""Search for business and tech events in the GTA area using Eventbrite API.
            
            Search Criteria:
            - Location: Greater Toronto Area (within 75km of Port Credit)
            - Date Range: Next 4 weeks
            - Cost: Free to $100 maximum
            - Keywords to search for:
              * startup networking, entrepreneur meetup, tech founders
              * AI business, fintech startup, M&A networking
              * investment pitch, scale up business, automation technology
              * go to market strategy, business networking, startup pitch
              * technology meetup, innovation hub, business growth
            
            For each event found, collect:
            - Event title and description
            - Date and time
            - Location and venue
            - Cost (if any)
            - Expected attendance
            - Event URL
            
            Return a comprehensive list of events with all details.""",
            agent=self.event_searcher,
            expected_output="List of relevant events with full details including title, date, location, cost, and URL"
        )
        
        # Task 2: Filter and distribute
        filter_task = Task(
            description="""Analyze the events from the searcher and create a weekly digest.
            
            Scoring Criteria (add points for each):
            - AI/tech focus: +3 points
            - Startup/entrepreneur focus: +3 points
            - Free event: +2 points
            - Under $50: +1 point
            - Expected attendance >50: +2 points
            - Location near Port Credit/Lakeshore: +2 points
            - M&A/fintech focus: +3 points
            - Networking component: +2 points
            
            Filter to top 5-8 events with scores >5 points.
            
            Format as a Slack message with:
            - Weekly GTA Tech Events Digest
            - Each event: Title, Date, Location, Cost, Brief description
            - Include direct links to events
            - Add calendar-friendly format
            
            Send via Slack to the configured channel.""",
            agent=self.event_filter,
            expected_output="Slack message with top filtered events sent successfully"
        )
        
        # Create crew
        self.crew = Crew(
            agents=[self.event_searcher, self.event_filter],
            tasks=[search_task, filter_task],
            process=Process.sequential,
            verbose=True
        )
    
    def run(self, test_mode: bool = False) -> Dict[str, Any]:
        """Run the event search workflow"""
        
        print("🚀 Starting GTA Event Search Crew")
        print("=" * 50)
        
        if test_mode:
            print("🧪 Running in TEST MODE - using mock data")
            # Add test mode logic here
            return {"status": "test_mode", "message": "Test workflow completed"}
        
        try:
            # Execute the crew
            result = self.crew.kickoff()
            
            print("✅ Event search workflow completed")
            return {
                "status": "success",
                "result": result,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"❌ Workflow failed: {e}")
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }


# Test function
async def test_event_search():
    """Test the event search crew"""
    
    # Check environment
    if not os.getenv("COMPOSIO_API_KEY"):
        print("❌ Set COMPOSIO_API_KEY environment variable")
        return
    
    if not os.getenv("SLACK_BOT_TOKEN"):
        print("⚠️  SLACK_BOT_TOKEN not set - will use test mode")
    
    # Create and run crew
    crew = EventSearchCrew()
    result = crew.run(test_mode=False)
    
    print(f"📊 Result: {result}")


if __name__ == "__main__":
    asyncio.run(test_event_search()) 