#!/usr/bin/env python3

import os
import json
import time
from dotenv import load_dotenv
from crew_core.serper_tool import SerperDevTool

load_dotenv()

def test_serper_results():
    """Test Serper with our search terms to see raw results"""
    
    if not os.getenv("SERPER_API_KEY"):
        print("❌ SERPER_API_KEY not set")
        return
    
    # Test search terms (32 total)
    search_terms = [
        # Original 12
        "tech networking Mississauga",
        "startup events Oakville", 
        "AI meetup GTA",
        "consultant networking Toronto",
        "business development events Toronto",
        "executive networking Toronto",
        "blockchain networking Toronto",
        "SaaS founder events Toronto",
        "pitch competition Toronto",
        "startup accelerator events Toronto",
        "M&A networking events Toronto",
        "innovation summit Toronto",
        
        # Additional 20
        "AI startup networking Toronto",
        "machine learning founder events Toronto",
        "AI entrepreneur meetup Toronto",
        "deep learning networking Toronto",
        "AI startup pitch events Toronto",
        "machine learning startup events Toronto",
        "AI founder networking Toronto",
        "AI startup accelerator events Toronto",
        "enterprise startup networking Toronto",
        "B2B startup events Toronto",
        "corporate startup partnerships Toronto",
        "enterprise AI events Toronto",
        "B2B founder networking Toronto",
        "corporate innovation events Toronto",
        "scale-up networking Toronto",
        "growth stage startup events Toronto",
        "Series A startup networking Toronto",
        "mid-stage startup events Toronto",
        "AI meetup Mississauga",
        "startup networking Oakville"
    ]
    
    # Initialize Serper tool
    serper_tool = SerperDevTool(
        country="ca",
        location="Toronto, Ontario, Canada", 
        locale="en"
    )
    
    all_results = {}
    
    print("🔍 Testing Serper with 32 search terms...")
    
    for i, term in enumerate(search_terms, 1):
        print(f"\n{i}/32: Testing '{term}'")
        
        try:
            # Call Serper directly
            result = serper_tool._run(search_query=term)
            
            # Store results
            all_results[term] = {
                'raw_result': result,
                'organic_count': len(result.get('organic', [])),
                'total_results': len(result.get('organic', []))
            }
            
            print(f"   ✅ Found {len(result.get('organic', []))} results")
            
            # Show first 3 results as preview
            organic_results = result.get('organic', [])
            for j, res in enumerate(organic_results[:3]):
                print(f"   {j+1}. {res.get('title', 'No title')}")
                print(f"      {res.get('link', 'No link')}")
            
            # Rate limiting
            time.sleep(1)
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            all_results[term] = {'error': str(e)}
    
    # Save results
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    filename = f"crew_core/serper_test_results_{timestamp}.json"
    
    with open(filename, 'w') as f:
        json.dump(all_results, f, indent=2)
    
    print(f"\n📊 Results saved to {filename}")
    
    # Summary
    total_results = sum(r.get('organic_count', 0) for r in all_results.values() if 'organic_count' in r)
    print(f"\n📈 Total results found: {total_results}")
    print(f"📈 Average per term: {total_results/len(search_terms):.1f}")

if __name__ == "__main__":
    test_serper_results() 