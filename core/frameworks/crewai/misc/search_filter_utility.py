#!/usr/bin/env python3

from typing import Dict, List, Any
from core.tools.plugins.display.streaming_display import get_display

class SearchFilterUtility:
    """Utility for filtering search results before passing to agents to reduce token consumption."""
    
    def __init__(self):
        self.display = get_display()
        self.event_keywords = [
            'event', 'meetup', 'networking', 'ticket', 'register', 'rsvp',
            'conference', 'workshop', 'seminar', 'summit', 'expo', 'fair',
            'gathering', 'social', 'mixer', 'party', 'celebration', 'festival',
            'convention', 'symposium', 'forum', 'panel', 'discussion'
        ]
    
    def filter_search_results(self, search_results: Dict[str, Any]) -> Dict[str, Any]:
        """Filter search results to reduce token consumption and focus on events."""
        filtered_results = {}
        
        # Only keep organic results, skip non-essential features
        if "organic" in search_results:
            organic_results = search_results["organic"]
            filtered_organic = self._filter_organic_results(organic_results)
            filtered_results["organic"] = filtered_organic
            
            self.display.debug(f"Pre-filtered {len(organic_results)} organic results to {len(filtered_organic)} event-related results")
        
        # Keep search parameters for context
        if "searchParameters" in search_results:
            filtered_results["searchParameters"] = search_results["searchParameters"]
        
        return filtered_results
    
    def _filter_organic_results(self, organic_results: List[Dict]) -> List[Dict]:
        """Filter organic results to only include event-related content."""
        filtered_results = []
        
        for result in organic_results:
            title = result.get("title", "").lower()
            snippet = result.get("snippet", "").lower()
            
            # Check if result contains event-related keywords
            if self._is_event_related(title, snippet):
                # Extract only essential data to reduce tokens
                filtered_result = {
                    "title": result["title"],
                    "link": result["link"],
                    "snippet": result.get("snippet", "")
                }
                filtered_results.append(filtered_result)
        
        # Keep top 10 filtered results (or all if less than 10)
        return filtered_results[:10]
    
    def _is_event_related(self, title: str, snippet: str) -> bool:
        """Check if a result is event-related based on keywords."""
        text = f"{title} {snippet}"
        return any(keyword in text for keyword in self.event_keywords)
    
    def get_filtering_stats(self) -> Dict[str, Any]:
        """Get filtering statistics."""
        return {
            "filtering_enabled": True,
            "event_keywords": self.event_keywords,
            "keyword_count": len(self.event_keywords)
        }
    
    def estimate_token_savings(self, original_results: Dict[str, Any]) -> Dict[str, Any]:
        """Estimate token savings from filtering."""
        original_count = len(original_results.get("organic", []))
        filtered_count = len(self.filter_search_results(original_results).get("organic", []))
        
        # Rough token estimates
        tokens_per_result = 100  # Average tokens per search result
        tokens_saved = (original_count - filtered_count) * tokens_per_result
        
        return {
            "original_results": original_count,
            "filtered_results": filtered_count,
            "results_filtered_out": original_count - filtered_count,
            "estimated_tokens_saved": tokens_saved,
            "reduction_percentage": round(((original_count - filtered_count) / original_count * 100), 1) if original_count > 0 else 0
        } 