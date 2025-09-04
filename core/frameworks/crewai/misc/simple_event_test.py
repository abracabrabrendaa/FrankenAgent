#!/usr/bin/env python3
"""
Simple Event Test - Basic CrewAI workflow with Eventbrite
Tests agents working with tools and basic scoring
"""

import os
from dotenv import load_dotenv
from crewai import Crew, Task, Agent
from langchain_openai import ChatOpenAI
from composio_crewai import ComposioToolSet

# Load environment variables
load_dotenv()

def setup_eventbrite_connection():
    """Setup Eventbrite connection if not already connected"""
    
    api_key = os.getenv("COMPOSIO_API_KEY")
    if not api_key:
        print("❌ Set COMPOSIO_API_KEY environment variable")
        return None
    
    toolset = ComposioToolSet(api_key=api_key)
    
    # Check if we already have a connection
    existing_connection = os.getenv("EVENTBRITE_CONNECTION_ID")
    if existing_connection:
        print(f"✅ Using existing Eventbrite connection: {existing_connection}")
        return existing_connection
    
    # Get Eventbrite integration
    try:
        integration = toolset.get_integration(id="96b23ef6-3175-4a32-b604-1133df03c2ec")
        print(f"📋 Eventbrite integration found: {integration.name}")
        print(f"📋 Expected input fields: {integration.expectedInputFields}")
        
        # Initiate connection
        connection_request = toolset.initiate_connection(
            integration_id=integration.id,
            entity_id="kabrix1",
        )
        
        print(f"🔗 Connection initiated!")
        print(f"🔗 Redirect URL: {connection_request.redirectUrl}")
        print(f"🔗 Connected Account ID: {connection_request.connectedAccountId}")
        
        print("\n⚠️  Please complete the OAuth flow:")
        print(f"1. Visit: {connection_request.redirectUrl}")
        print("2. Authorize Eventbrite access")
        print("3. Return here and press Enter to continue...")
        
        input("Press Enter after completing OAuth...")
        
        return connection_request.connectedAccountId
        
    except Exception as e:
        print(f"❌ Failed to setup Eventbrite connection: {e}")
        return None

def basic_scoring(event):
    """Simple additive scoring function"""
    score = 0
    title = event.get('title', '').lower()
    description = event.get('description', '').lower()
    
    # Basic scoring criteria
    if 'startup' in title or 'startup' in description: score += 3
    if 'ai' in title or 'ai' in description: score += 3
    if 'tech' in title or 'tech' in description: score += 2
    if 'networking' in title or 'networking' in description: score += 2
    if 'entrepreneur' in title or 'entrepreneur' in description: score += 2
    if 'free' in title or 'free' in description: score += 1
    
    return score

def main():
    print("🚀 Simple Event Test - CrewAI + Eventbrite")
    print("=" * 50)
    
    # Initialize Composio for CrewAI tools
    api_key = os.getenv("COMPOSIO_API_KEY")
    composio_toolset = ComposioToolSet(api_key=api_key)
    
    # Get all available Eventbrite tools
    all_tools = composio_toolset.get_tools()
    eventbrite_tools = [tool for tool in all_tools if 'eventbrite' in tool.name.lower()]
    
    print(f"📋 Available Eventbrite tools:")
    for tool in eventbrite_tools:
        print(f"  - {tool.name}: {tool.description}")
    
    # Use the first Eventbrite tool for now
    tools = eventbrite_tools[:1] if eventbrite_tools else []
    print(f"✅ Using {len(tools)} Eventbrite tools")
    
    # Create agents with tools
    searcher = Agent(
        role="Event Searcher",
        goal="Find tech and startup events in Toronto using Eventbrite",
        backstory="You search for relevant business and tech events.",
        verbose=True,
        tools=tools,
        llm=ChatOpenAI()
    )
    
    scorer = Agent(
        role="Event Scorer", 
        goal="Score events and pick the best ones",
        backstory="You evaluate event quality and relevance.",
        verbose=True,
        tools=tools,
        llm=ChatOpenAI()
    )
    
    # Create tasks
    search_task = Task(
        description="Search Eventbrite for tech and startup events in Toronto area. Look for keywords: startup, AI, tech, networking, entrepreneur. Return list of events with title, date, location, cost.",
        agent=searcher,
        expected_output="List of events found"
    )
    
    score_task = Task(
        description="Score the events using basic criteria. Pick top 3 events and explain why they were selected.",
        agent=scorer,
        expected_output="Top 3 events with scores and reasoning"
    )
    
    # Create crew
    crew = Crew(
        agents=[searcher, scorer],
        tasks=[search_task, score_task],
        verbose=True
    )
    
    # Run crew
    print("⚡ Running crew...")
    result = crew.kickoff()
    
    print("\n📊 RESULT:")
    print("=" * 30)
    print(result)

if __name__ == "__main__":
    main() 