import json
import time
import sys
import os
from datetime import datetime
from typing import List, Dict, Any

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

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

For each of these {len(chunk)} events, provide:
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
        print(f"  Sending chunk of {len(chunk)} events to LLM...")
        response = chat_with_deepseek(prompt, temperature=0.1)
        content = response.get('content', '')
        
        print(f"  Received response length: {len(content)} characters")
        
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
            
            print(f"  Successfully parsed {len(analysis)} events")
            return analysis
        else:
            print(f"  Could not parse JSON from response")
            print(f"  Response preview: {content[:200]}...")
            return []
            
    except Exception as e:
        print(f"  Error analyzing chunk: {e}")
        return []

def run_simple_analysis(all_scores: List[List[Dict]]) -> Dict[str, Any]:
    """Run simple analysis on scored results."""
    
    # Flatten all scores
    all_events = []
    for chunk_scores in all_scores:
        all_events.extend(chunk_scores)
    
    # Calculate basic stats
    total_events = len(all_events)
    events_with_dates = sum(1 for e in all_events if e.get('has_date') == 'yes')
    future_events = sum(1 for e in all_events if e.get('future_event') == 'yes')
    
    score_1_3 = sum(1 for e in all_events if 1 <= e.get('score', 0) <= 3)
    score_4_6 = sum(1 for e in all_events if 4 <= e.get('score', 0) <= 6)
    score_7_10 = sum(1 for e in all_events if 7 <= e.get('score', 0) <= 10)
    
    rich_data = sum(1 for e in all_events if e.get('data_quality') == 'rich')
    medium_data = sum(1 for e in all_events if e.get('data_quality') == 'medium')
    poor_data = sum(1 for e in all_events if e.get('data_quality') == 'poor')
    
    return {
        "total_events": total_events,
        "events_with_dates": events_with_dates,
        "future_events": future_events,
        "score_distribution": {
            "1-3": score_1_3,
            "4-6": score_4_6,
            "7-10": score_7_10
        },
        "data_quality_distribution": {
            "rich": rich_data,
            "medium": medium_data,
            "poor": poor_data
        }
    }

def main():
    """Test function with just 2 chunks."""
    
    # Load raw results
    raw_results = load_raw_results('crew_core/cumulative_analysis_20250722_163658.json')
    print(f"Loaded {len(raw_results)} events")
    
    # Take just first 50 events (2 chunks)
    test_results = raw_results[:50]
    print(f"Testing with first {len(test_results)} events")
    
    # Split into chunks
    chunks = chunk_results(test_results, 25)
    print(f"Split into {len(chunks)} chunks of 25 events each")
    
    # Analyze each chunk
    all_scores = []
    for i, chunk in enumerate(chunks):
        print(f"Analyzing chunk {i+1}/{len(chunks)}...")
        chunk_scores = analyze_chunk_with_llm(chunk)
        all_scores.append(chunk_scores)
        
        # Save progress after each chunk
        with open(f'crew_core/test_chunk_analysis_progress_{i+1}.json', 'w') as f:
            json.dump(chunk_scores, f, indent=2)
        
        print(f"  Saved chunk {i+1} results")
        
        # Small delay to avoid rate limiting
        time.sleep(2)
    
    # Run simple analysis
    print("Running simple analysis...")
    analysis_results = run_simple_analysis(all_scores)
    
    # Save final results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    with open(f'crew_core/test_chunked_analysis_results_{timestamp}.json', 'w') as f:
        json.dump({
            "all_scores": all_scores,
            "analysis": analysis_results
        }, f, indent=2)
    
    print(f"Test complete! Results saved to test_chunked_analysis_results_{timestamp}.json")
    print("\nTest Analysis Results:")
    print(f"Total events analyzed: {analysis_results['total_events']}")
    print(f"Events with dates: {analysis_results['events_with_dates']}")
    print(f"Future events: {analysis_results['future_events']}")
    print(f"Score distribution: {analysis_results['score_distribution']}")
    print(f"Data quality: {analysis_results['data_quality_distribution']}")

if __name__ == "__main__":
    main() 