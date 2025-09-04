#!/usr/bin/env python3

import json
import os
from collections import Counter, defaultdict
from typing import Dict, List, Any

def analyze_workflow_logs():
    """Quick analysis of existing workflow logs for search term effectiveness"""
    
    logs_dir = "workflow_logs"
    
    # Load search terms from JSON file
    try:
        with open('optimized_search_terms.json', 'r') as f:
            search_terms_data = json.load(f)
            search_terms = search_terms_data.get('individual_search_terms', [])
        print(f"SUCCESS: Loaded {len(search_terms)} search terms from optimized_search_terms.json")
    except Exception as e:
        print(f"ERROR: Error loading search terms: {e}")
        return
    
    # Track data across all runs
    all_runs = []
    search_term_appearances = Counter()
    search_term_rankings = defaultdict(list)
    event_counts = []
    
    # Read all workflow logs
    for filename in os.listdir(logs_dir):
        if filename.startswith("broad_search_baseline_") and filename.endswith(".json"):
            filepath = os.path.join(logs_dir, filename)
            
            try:
                with open(filepath, 'r') as f:
                    log_data = json.load(f)
                
                run_data = {
                    'timestamp': filename.split('_')[-1].replace('.json', ''),
                    'duration': log_data.get('total_duration', 0),
                    'final_events': log_data.get('final_metrics', {}).get('final_events', 0),
                    'final_networking': log_data.get('final_metrics', {}).get('final_networking', 0),
                    'best_search_terms': log_data.get('final_metrics', {}).get('best_search_terms', ''),
                    'best_search_terms_ranked': log_data.get('final_metrics', {}).get('best_search_terms_ranked', '')
                }
                
                all_runs.append(run_data)
                event_counts.append(run_data['final_events'])
                
                # Extract search terms from best_search_terms
                best_terms = run_data['best_search_terms']
                if best_terms:
                    # Parse the comma-separated list
                    terms = [term.strip() for term in best_terms.split(',')]
                    for i, term in enumerate(terms):
                        # Find which of our 8 search terms this matches
                        for search_term in search_terms:
                            if search_term.lower() in term.lower():
                                search_term_appearances[search_term] += 1
                                search_term_rankings[search_term].append(i + 1)  # 1-based ranking
                                break
                
            except Exception as e:
                print(f"Error reading {filename}: {e}")
    
    # Analysis Results
    print("=" * 60)
    print("QUICK SEARCH TERM EFFECTIVENESS ANALYSIS")
    print("=" * 60)
    
    print(f"\n🔍 Search Terms Being Analyzed ({len(search_terms)} total):")
    for i, term in enumerate(search_terms, 1):
        print(f"   {i:2d}. {term}")
    
    print(f"\n📊 Total Runs Analyzed: {len(all_runs)}")
    print(f"📅 Date Range: {min(all_runs, key=lambda x: x['timestamp'])['timestamp']} to {max(all_runs, key=lambda x: x['timestamp'])['timestamp']}")
    
    # Individual Run Analysis
    print(f"\n" + "=" * 60)
    print("INDIVIDUAL RUN ANALYSIS")
    print("=" * 60)
    
    # Sort runs by timestamp (oldest to newest)
    sorted_runs = sorted(all_runs, key=lambda x: x['timestamp'])
    
    for i, run in enumerate(sorted_runs, 1):
        print(f"\nRUN {i}: {run['timestamp']}")
        print(f"   Events: {run['final_events']} total, {run['final_networking']} networking")
        print(f"   Duration: {run['duration']:.1f}s")
        
        if run['best_search_terms']:
            print(f"   Best Terms: {run['best_search_terms']}")
        
        # Show which search terms appeared in this run
        run_terms = []
        if run['best_search_terms']:
            terms = [term.strip() for term in run['best_search_terms'].split(',')]
            for term in terms:
                for search_term in search_terms:
                    if search_term.lower() in term.lower():
                        run_terms.append(search_term)
                        break
        
        if run_terms:
            print(f"   Matched Terms: {', '.join(run_terms)}")
        else:
            print(f"   No search terms matched in analysis")
    
    # Aggregated Analysis
    print(f"\n" + "=" * 60)
    print("AGGREGATED ANALYSIS")
    print("=" * 60)
    
    print(f"\n🎯 Event Count Summary:")
    print(f"   Average events per run: {sum(event_counts) / len(event_counts):.1f}")
    print(f"   Range: {min(event_counts)} - {max(event_counts)} events")
    print(f"   Total events across all runs: {sum(event_counts)}")
    
    print(f"\n🏆 Search Term Performance (Appearances in 'Best' Lists):")
    for search_term in search_terms:
        appearances = search_term_appearances[search_term]
        avg_ranking = sum(search_term_rankings[search_term]) / len(search_term_rankings[search_term]) if search_term_rankings[search_term] else 0
        print(f"   {search_term}: {appearances} appearances (avg rank: {avg_ranking:.1f})")
    
    print(f"\n📈 Top Performing Search Terms:")
    top_terms = search_term_appearances.most_common()
    for i, (term, count) in enumerate(top_terms, 1):
        print(f"   {i}. {term}: {count} appearances")
    
    print(f"\nKey Insights:")
    if search_term_appearances:
        most_common = search_term_appearances.most_common(1)[0]
        print(f"   Most consistent performer: {most_common[0]} ({most_common[1]} appearances)")
    
    # Check for terms that never appear
    never_appearing = [term for term in search_terms if search_term_appearances[term] == 0]
    if never_appearing:
        print(f"   Terms never in 'best' lists: {len(never_appearing)} terms")
        print(f"      Examples: {', '.join(never_appearing[:5])}{'...' if len(never_appearing) > 5 else ''}")
    
    # Performance trends
    print(f"\nPerformance Trends:")
    recent_3_runs = sorted_runs[-3:]
    recent_avg = sum(r['final_events'] for r in recent_3_runs) / len(recent_3_runs)
    print(f"   Recent 3 runs average: {recent_avg:.1f} events")
    print(f"   Overall average: {sum(event_counts) / len(event_counts):.1f} events")
    
    print("=" * 60)

if __name__ == "__main__":
    analyze_workflow_logs() 