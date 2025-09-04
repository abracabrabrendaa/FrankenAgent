import json
import time
import sys
import os
from datetime import datetime
from typing import List, Dict, Any

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv

load_dotenv()

def load_raw_results(file_path: str) -> List[Dict[str, Any]]:
    """Load the raw results from the cumulative analysis file."""
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data.get('all_events', [])

def chunk_results(results: List[Dict], chunk_size: int = 25) -> List[List[Dict]]:
    """Split results into chunks of specified size."""
    return [results[i:i + chunk_size] for i in range(0, len(results), chunk_size)]

def format_chunk_for_llm(chunk: List[Dict]) -> str:
    """Format a chunk of events for LLM analysis."""
    formatted_events = []
    for i, event in enumerate(chunk, 1):
        formatted_event = f"{i}. Title: {event.get('title', 'N/A')}\n"
        formatted_event += f"   URL: {event.get('url', 'N/A')}\n"
        formatted_event += f"   Domain: {event.get('domain', 'N/A')}\n"
        formatted_event += f"   Search Term: {event.get('search_term', 'N/A')}\n"
        formatted_event += f"   Date: {event.get('date', 'N/A')}\n"
        formatted_event += f"   Snippet: {event.get('snippet', 'N/A')}\n"
        formatted_events.append(formatted_event)
    
    return "\n".join(formatted_events)

def analyze_chunk_with_llm(chunk: List[Dict]) -> List[Dict]:
    """Analyze a chunk of 25 events using LLM."""
    from core.llms.deepseek_chat import chat_with_deepseek
    
    formatted_events = format_chunk_for_llm(chunk)
    
    prompt = f"""
Today's date: July 22, 2025

For each of these 25 events, provide:
- Score (1-10): How good for meeting customers/partners?
- Has date? yes/no
- Future event? yes/no (if has date and is after July 22, 2025)
- Data quality: rich/medium/poor (based on what's in the snippet)

Events:
{formatted_events}

Provide your analysis in JSON format with this structure:
[
  {{
    "event_number": 1,
    "score": 7,
    "has_date": "yes",
    "future_event": "yes",
    "data_quality": "medium"
  }},
  ...
]
"""
    
    try:
        response = chat_with_deepseek(prompt, temperature=0.1)
        content = response.get('content', '')
        
        # Find JSON in the response
        start_idx = content.find('[')
        end_idx = content.rfind(']') + 1
        if start_idx != -1 and end_idx != -1:
            json_str = content[start_idx:end_idx]
            analysis = json.loads(json_str)
            
            # Add original event data to analysis
            for i, event_analysis in enumerate(analysis):
                if i < len(chunk):
                    event_analysis['original_event'] = chunk[i]
            
            return analysis
        else:
            print(f"Could not parse JSON from response: {content}")
            return []
            
    except Exception as e:
        print(f"Error analyzing chunk: {e}")
        return []

def run_comprehensive_analysis(all_scores: List[List[Dict]]) -> Dict[str, Any]:
    """Run comprehensive analysis on all scored results."""
    from core.llms.deepseek_chat import chat_with_deepseek
    
    # Flatten all scores
    all_events = []
    for chunk_scores in all_scores:
        all_events.extend(chunk_scores)
    
    # Prepare data for summary
    summary_data = {
        "total_events": len(all_events),
        "events_with_dates": sum(1 for e in all_events if e.get('has_date') == 'yes'),
        "future_events": sum(1 for e in all_events if e.get('future_event') == 'yes'),
        "score_distribution": {
            "1-3": sum(1 for e in all_events if 1 <= e.get('score', 0) <= 3),
            "4-6": sum(1 for e in all_events if 4 <= e.get('score', 0) <= 6),
            "7-10": sum(1 for e in all_events if 7 <= e.get('score', 0) <= 10)
        },
        "data_quality_distribution": {
            "rich": sum(1 for e in all_events if e.get('data_quality') == 'rich'),
            "medium": sum(1 for e in all_events if e.get('data_quality') == 'medium'),
            "poor": sum(1 for e in all_events if e.get('data_quality') == 'poor')
        },
        "all_events": all_events
    }
    
    summary_prompt = f"""
Today's date: July 22, 2025

Analyze these {len(all_events)} scored events and tell me:

**Distribution:**
- How many events have a date?
- How many score 1-3, 4-6, 7-10?
- How many are future events (after July 22, 2025)?

**Data Quality:**
- Which URLs have rich data in snippets (don't need scraping)?
- Which URLs have poor data in snippets (might need scraping)?
- Which search terms found the most events with dates?

**Scraping Candidates:**
- How many events have poor data quality?
- Which platforms/domains have the most events with poor data?

**Key Insights:**
- What patterns do you see in the data?
- Which search terms are most effective?
- What types of events are most valuable?

Summary data: {json.dumps(summary_data, indent=2)}
"""
    
    try:
        response = chat_with_deepseek(summary_prompt, temperature=0.1)
        
        return {
            "summary_analysis": response.get('content', ''),
            "summary_data": summary_data
        }
        
    except Exception as e:
        print(f"Error in comprehensive analysis: {e}")
        return {"summary_analysis": "Error occurred", "summary_data": summary_data}

def main():
    """Main function to run the chunked analysis."""
    
    # Load raw results
    raw_results = load_raw_results('crew_core/cumulative_analysis_20250722_163658.json')
    print(f"Loaded {len(raw_results)} events")
    
    # Split into chunks
    chunks = chunk_results(raw_results, 25)
    print(f"Split into {len(chunks)} chunks of 25 events each")
    
    # Analyze each chunk
    all_scores = []
    for i, chunk in enumerate(chunks):
        print(f"Analyzing chunk {i+1}/{len(chunks)}...")
        chunk_scores = analyze_chunk_with_llm(chunk)
        all_scores.append(chunk_scores)
        
        # Save progress after each chunk
        with open(f'crew_core/chunk_analysis_progress_{i+1}.json', 'w') as f:
            json.dump(chunk_scores, f, indent=2)
        
        # Small delay to avoid rate limiting
        time.sleep(1)
    
    # Run comprehensive analysis
    print("Running comprehensive analysis...")
    comprehensive_results = run_comprehensive_analysis(all_scores)
    
    # Save final results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    with open(f'crew_core/chunked_analysis_results_{timestamp}.json', 'w') as f:
        json.dump({
            "all_scores": all_scores,
            "comprehensive_analysis": comprehensive_results
        }, f, indent=2)
    
    print(f"Analysis complete! Results saved to chunked_analysis_results_{timestamp}.json")
    print("\nSummary Analysis:")
    print(comprehensive_results["summary_analysis"])

if __name__ == "__main__":
    main() 
