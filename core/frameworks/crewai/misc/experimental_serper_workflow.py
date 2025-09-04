import json
import time
from datetime import datetime
import os
from dotenv import load_dotenv
from crew_core.serper_tool import SerperDevTool

load_dotenv()

def load_search_terms():
    """Load search terms from JSON file"""
    with open('crew_core/experimental_search_terms.json', 'r') as f:
        return json.load(f)

def run_serper_searches(search_terms):
    """Run Serper searches for all terms and log results"""
    
    if not os.getenv("SERPER_API_KEY"):
        print("❌ SERPER_API_KEY not set")
        return []
    
    serper_tool = SerperDevTool(
        country="ca",
        location="Toronto, Ontario, Canada", 
        locale="en"
    )
    all_results = []
    
    print(f"Starting Serper searches for {len(search_terms)} terms...")
    
    for i, term in enumerate(search_terms, 1):
        print(f"[{i}/{len(search_terms)}] Searching: {term}")
        
        try:
            # Run Serper search
            result = serper_tool._run(search_query=term)
            
            # Extract organic results
            organic_results = result.get('organic', [])
            
            # Add search term to each result for tracking
            for result_item in organic_results:
                result_item['search_term'] = term
                result_item['search_index'] = i
            
            all_results.extend(organic_results)
            print(f"  ✓ Found {len(organic_results)} results")
            
            # Small delay to be respectful
            time.sleep(1)
            
        except Exception as e:
            print(f"  ✗ Error searching '{term}': {e}")
            continue
    
    return all_results

def save_results(results, filename=None):
    """Save results to JSON file with timestamp"""
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"crew_core/experimental_serper_results_{timestamp}.json"
    
    with open(filename, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"Results saved to: {filename}")
    return filename

def main():
    """Main workflow execution"""
    print("=== Experimental Serper Search Workflow ===")
    print(f"Started at: {datetime.now()}")
    
    # Load search terms
    search_terms = load_search_terms()
    print(f"Loaded {len(search_terms)} search terms")
    
    # Run searches
    results = run_serper_searches(search_terms)
    
    # Save results
    filename = save_results(results)
    
    # Summary
    print(f"\n=== Summary ===")
    print(f"Total results: {len(results)}")
    print(f"Results file: {filename}")
    print(f"Completed at: {datetime.now()}")

if __name__ == "__main__":
    main() 