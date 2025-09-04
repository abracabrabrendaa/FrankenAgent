#!/usr/bin/env python3
"""
Test Eventbrite API directly
Simple test to see what the Eventbrite API actually returns
"""

import os
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

def test_eventbrite_api():
    """Test the Eventbrite API directly"""
    
    api_key = os.getenv("EVENTBRITE_TOKEN")
    if not api_key:
        print("❌ Set EVENTBRITE_TOKEN environment variable")
        return
    
    print("🧪 Testing Eventbrite API Directly")
    print("=" * 40)
    
    # Get date range for next 30 days
    now = datetime.now()
    start_date = now.isoformat() + "Z"
    end_date = (now + timedelta(days=30)).isoformat() + "Z"
    
    print(f"📅 Date Range: {start_date} to {end_date}")
    
    # Eventbrite API endpoint
    url = "https://www.eventbriteapi.com/v3/destination/search/"
    
    # Parameters
    params = {
        "q": "tech meetups Toronto",
        "start_date.range_start": start_date,
        "start_date.range_end": end_date,
        "page_size": 10,
        "expand": "venue"
    }
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    try:
        print("🔍 Making API request...")
        response = requests.get(url, params=params, headers=headers)
        
        print(f"📊 Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            events = data.get("events", [])
            
            print(f"✅ Found {len(events)} events")
            print("\n📋 Events:")
            print("=" * 30)
            
            for i, event in enumerate(events[:5], 1):
                name = event.get("name", {}).get("text", "Unknown")
                start = event.get("start", {}).get("local", "Unknown")
                venue = event.get("venue", {})
                venue_name = venue.get("name", "Unknown") if venue else "Unknown"
                cost = event.get("ticket_availability", {}).get("minimum_ticket_price", {})
                cost_text = cost.get("display", "Unknown") if cost else "Unknown"
                
                print(f"{i}. {name}")
                print(f"   Date: {start}")
                print(f"   Venue: {venue_name}")
                print(f"   Cost: {cost_text}")
                print()
        else:
            print(f"❌ API Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_eventbrite_api() 