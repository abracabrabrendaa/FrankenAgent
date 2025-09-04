import json
import time
import sys
import os
from datetime import datetime
from typing import List, Dict, Any
from collections import defaultdict
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def load_all_chunk_results():
    """Load all chunk results that have been processed."""
    all_events = []
    
    # Load all available chunk files
    for i in range(1, 17):  # 16 chunks total
        chunk_file = f'crew_core/chunk_analysis_progress_{i}.json'
        if os.path.exists(chunk_file):
            try:
                with open(chunk_file, 'r') as f:
                    chunk_data = json.load(f)
                    all_events.extend(chunk_data)
                print(f"Loaded chunk {i}: {len(chunk_data)} events")
            except Exception as e:
                print(f"Error loading chunk {i}: {e}")
        else:
            print(f"Chunk {i} file not found")
    
    return all_events

def calculate_basic_stats(all_events: List[Dict]) -> Dict[str, Any]:
    """Calculate basic statistics from all events."""
    total_events = len(all_events)
    
    # Basic counts
    events_with_dates = sum(1 for e in all_events if e.get('has_date') == 'yes')
    future_events = sum(1 for e in all_events if e.get('future_event') == 'yes')
    
    # Score distribution
    score_1_3 = sum(1 for e in all_events if 1 <= e.get('score', 0) <= 3)
    score_4_6 = sum(1 for e in all_events if 4 <= e.get('score', 0) <= 6)
    score_7_10 = sum(1 for e in all_events if 7 <= e.get('score', 0) <= 10)
    
    # Data quality distribution
    rich_data = sum(1 for e in all_events if e.get('data_quality') == 'rich')
    medium_data = sum(1 for e in all_events if e.get('data_quality') == 'medium')
    poor_data = sum(1 for e in all_events if e.get('data_quality') == 'poor')
    
    # Search term analysis
    search_term_counts = defaultdict(int)
    search_term_scores = defaultdict(list)
    for event in all_events:
        search_term = event.get('original_event', {}).get('search_term', 'unknown')
        search_term_counts[search_term] += 1
        search_term_scores[search_term].append(event.get('score', 0))
    
    # Domain analysis
    domain_counts = defaultdict(int)
    domain_scores = defaultdict(list)
    domain_data_quality = defaultdict(lambda: {'rich': 0, 'medium': 0, 'poor': 0})
    for event in all_events:
        domain = event.get('original_event', {}).get('domain', 'unknown')
        domain_counts[domain] += 1
        domain_scores[domain].append(event.get('score', 0))
        data_quality = event.get('data_quality', 'poor')
        domain_data_quality[domain][data_quality] += 1
    
    # High-value events (score 7-10 with dates)
    high_value_events = [e for e in all_events if e.get('score', 0) >= 7 and e.get('has_date') == 'yes']
    
    # Events needing scraping (poor data quality)
    need_scraping = [e for e in all_events if e.get('data_quality') == 'poor']
    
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
        },
        "search_term_analysis": {
            "counts": dict(search_term_counts),
            "average_scores": {term: sum(scores)/len(scores) for term, scores in search_term_scores.items()}
        },
        "domain_analysis": {
            "counts": dict(domain_counts),
            "average_scores": {domain: sum(scores)/len(scores) for domain, scores in domain_scores.items()},
            "data_quality": dict(domain_data_quality)
        },
        "high_value_events": high_value_events,
        "need_scraping": need_scraping
    }

def analyze_search_terms_with_llm(stats: Dict[str, Any]):
    """Use LLM to analyze search term effectiveness."""
    from core.llms.deepseek_chat import chat_with_deepseek
    
    search_terms = stats['search_term_analysis']['counts']
    avg_scores = stats['search_term_analysis']['average_scores']
    
    # Create summary of search term performance
    term_summary = []
    for term, count in search_terms.items():
        avg_score = avg_scores.get(term, 0)
        term_summary.append(f"- {term}: {count} events, avg score {avg_score:.1f}")
    
    prompt = f"""
Today's date: July 22, 2025

Analyze these search term results for finding business networking events:

Search Term Performance:
{chr(10).join(term_summary)}

Total events found: {stats['total_events']}
Events with dates: {stats['events_with_dates']}
Future events: {stats['future_events']}
High-value events (score 7-10 with dates): {len(stats['high_value_events'])}

Provide insights on:
1. Which search terms are most effective for finding events with dates?
2. Which search terms find the highest-scoring events?
3. What patterns do you see in the most successful search terms?
4. Recommendations for optimizing search terms for future runs.

Keep your analysis concise and actionable.
"""
    
    try:
        response = chat_with_deepseek(prompt, temperature=0.1)
        return response.get('content', '')
    except Exception as e:
        print(f"Error in search term analysis: {e}")
        return "Error occurred during search term analysis"

def analyze_scraping_strategy_with_llm(stats: Dict[str, Any]):
    """Use LLM to analyze scraping strategy."""
    from core.llms.deepseek_chat import chat_with_deepseek
    
    # Get top domains needing scraping
    domains_needing_scraping = {}
    for event in stats['need_scraping']:
        domain = event.get('original_event', {}).get('domain', 'unknown')
        domains_needing_scraping[domain] = domains_needing_scraping.get(domain, 0) + 1
    
    # Sort by count
    top_domains = sorted(domains_needing_scraping.items(), key=lambda x: x[1], reverse=True)[:10]
    
    domain_summary = []
    for domain, count in top_domains:
        domain_summary.append(f"- {domain}: {count} events need scraping")
    
    prompt = f"""
Today's date: July 22, 2025

Analyze this scraping strategy for business networking events:

Data Quality Distribution:
- Rich data: {stats['data_quality_distribution']['rich']} events (don't need scraping)
- Medium data: {stats['data_quality_distribution']['medium']} events (might need scraping)
- Poor data: {stats['data_quality_distribution']['poor']} events (need scraping)

Top domains needing scraping:
{chr(10).join(domain_summary)}

High-value events found: {len(stats['high_value_events'])} (score 7-10 with dates)

Provide insights on:
1. Which domains should be prioritized for scraping?
2. How much scraping effort is needed vs. potential value?
3. What types of events are most likely to need scraping?
4. Recommendations for efficient scraping strategy.

Keep your analysis concise and actionable.
"""
    
    try:
        response = chat_with_deepseek(prompt, temperature=0.1)
        return response.get('content', '')
    except Exception as e:
        print(f"Error in scraping strategy analysis: {e}")
        return "Error occurred during scraping strategy analysis"

def main():
    """Run comprehensive analysis on all chunks."""
    print("Loading all chunk results...")
    all_events = load_all_chunk_results()
    
    if not all_events:
        print("No chunk results found. Please run the chunked analysis first.")
        return
    
    print(f"Loaded {len(all_events)} total events")
    
    # Calculate basic statistics
    print("Calculating basic statistics...")
    stats = calculate_basic_stats(all_events)
    
    # Run LLM analyses
    print("Analyzing search term effectiveness...")
    search_analysis = analyze_search_terms_with_llm(stats)
    
    print("Analyzing scraping strategy...")
    scraping_analysis = analyze_scraping_strategy_with_llm(stats)
    
    # Compile final results
    comprehensive_results = {
        "basic_stats": stats,
        "search_term_analysis": search_analysis,
        "scraping_strategy_analysis": scraping_analysis,
        "high_value_events": stats['high_value_events'][:20],  # Top 20 for reference
        "timestamp": datetime.now().isoformat()
    }
    
    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f'crew_core/comprehensive_analysis_results_{timestamp}.json'
    
    with open(output_file, 'w') as f:
        json.dump(comprehensive_results, f, indent=2)
    
    print(f"\n=== COMPREHENSIVE ANALYSIS COMPLETE ===")
    print(f"Results saved to: {output_file}")
    print()
    print(f"Total events analyzed: {stats['total_events']}")
    print(f"Events with dates: {stats['events_with_dates']} ({stats['events_with_dates']/stats['total_events']*100:.1f}%)")
    print(f"Future events: {stats['future_events']} ({stats['future_events']/stats['total_events']*100:.1f}%)")
    print(f"High-value events: {len(stats['high_value_events'])}")
    print(f"Events needing scraping: {len(stats['need_scraping'])} ({len(stats['need_scraping'])/stats['total_events']*100:.1f}%)")
    print()
    print("Score Distribution:")
    print(f"  1-3: {stats['score_distribution']['1-3']} ({stats['score_distribution']['1-3']/stats['total_events']*100:.1f}%)")
    print(f"  4-6: {stats['score_distribution']['4-6']} ({stats['score_distribution']['4-6']/stats['total_events']*100:.1f}%)")
    print(f"  7-10: {stats['score_distribution']['7-10']} ({stats['score_distribution']['7-10']/stats['total_events']*100:.1f}%)")
    print()
    print("Data Quality:")
    print(f"  Rich: {stats['data_quality_distribution']['rich']} ({stats['data_quality_distribution']['rich']/stats['total_events']*100:.1f}%)")
    print(f"  Medium: {stats['data_quality_distribution']['medium']} ({stats['data_quality_distribution']['medium']/stats['total_events']*100:.1f}%)")
    print(f"  Poor: {stats['data_quality_distribution']['poor']} ({stats['data_quality_distribution']['poor']/stats['total_events']*100:.1f}%)")
    print()
    print("=== SEARCH TERM ANALYSIS ===")
    print(search_analysis)
    print()
    print("=== SCRAPING STRATEGY ANALYSIS ===")
    print(scraping_analysis)

if __name__ == "__main__":
    main() 