#!/usr/bin/env python3

import json
import os
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from core.tools.logging.debug import debug

class CacheManager:
    """Manages caching of search results with expiration."""
    
    def __init__(self, cache_dir: str = "crew_core/cache", expiration_hours: int = 24):
        self.cache_dir = cache_dir
        self.expiration_hours = expiration_hours
        
        # Ensure cache directory exists
        os.makedirs(cache_dir, exist_ok=True)
    
    def _get_cache_filename(self, search_term: str) -> str:
        """Generate cache filename for a search term."""
        # Sanitize search term for filename
        safe_term = search_term.replace(" ", "_").replace("/", "_").replace("\\", "_")
        return os.path.join(self.cache_dir, f"{safe_term}.json")
    
    def _is_cache_valid(self, cache_data: Dict) -> bool:
        """Check if cached data is still valid (not expired)."""
        if "expires" not in cache_data:
            return False
        
        try:
            expires_time = datetime.fromisoformat(cache_data["expires"])
            return datetime.now() < expires_time
        except (ValueError, TypeError):
            return False
    
    def get_cached_results(self, search_term: str) -> Optional[List[Dict]]:
        """Get cached results for a search term if valid."""
        cache_file = self._get_cache_filename(search_term)
        
        if not os.path.exists(cache_file):
            return None
        
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)
            
            if not self._is_cache_valid(cache_data):
                debug.log(f"Cache expired for: {search_term}", category="cache")
                return None
            
            debug.log(f"Using cached results for: {search_term} ({len(cache_data.get('events', []))} events)", category="cache")
            return cache_data.get("events", [])
            
        except (json.JSONDecodeError, IOError) as e:
            debug.log(f"Error reading cache for {search_term}: {e}", category="cache")
            return None
    
    def save_results(self, search_term: str, events: List[Dict]) -> bool:
        """Save search results to cache."""
        cache_file = self._get_cache_filename(search_term)
        
        # Calculate expiration time
        expires_time = datetime.now() + timedelta(hours=self.expiration_hours)
        
        cache_data = {
            "search_term": search_term,
            "timestamp": datetime.now().isoformat(),
            "expires": expires_time.isoformat(),
            "events": events
        }
        
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=2, ensure_ascii=False)
            
            debug.log(f"Cached {len(events)} events for: {search_term}", category="cache")
            return True
            
        except IOError as e:
            debug.log(f"Error saving cache for {search_term}: {e}", category="cache")
            return False
    
    def clear_cache(self, search_term: Optional[str] = None) -> bool:
        """Clear cache for specific search term or all cache."""
        try:
            if search_term:
                cache_file = self._get_cache_filename(search_term)
                if os.path.exists(cache_file):
                    os.remove(cache_file)
                    debug.log(f"Cleared cache for: {search_term}", category="cache")
                    return True
                return False
            else:
                # Clear all cache files
                for filename in os.listdir(self.cache_dir):
                    if filename.endswith('.json'):
                        os.remove(os.path.join(self.cache_dir, filename))
                debug.log("Cleared all cache files", category="cache")
                return True
        except IOError as e:
            debug.log(f"Error clearing cache: {e}", category="cache")
            return False
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        stats = {
            "total_files": 0,
            "valid_files": 0,
            "expired_files": 0,
            "total_events": 0
        }
        
        try:
            for filename in os.listdir(self.cache_dir):
                if filename.endswith('.json'):
                    stats["total_files"] += 1
                    cache_file = os.path.join(self.cache_dir, filename)
                    
                    try:
                        with open(cache_file, 'r', encoding='utf-8') as f:
                            cache_data = json.load(f)
                        
                        if self._is_cache_valid(cache_data):
                            stats["valid_files"] += 1
                            stats["total_events"] += len(cache_data.get("events", []))
                        else:
                            stats["expired_files"] += 1
                            
                    except (json.JSONDecodeError, IOError):
                        stats["expired_files"] += 1
                        
        except IOError:
            pass
        
        return stats
    
    def merge_cached_events(self, search_terms: List[str]) -> List[Dict]:
        """Get all cached events for multiple search terms."""
        all_events = []
        cached_terms = []
        
        for search_term in search_terms:
            cached_events = self.get_cached_results(search_term)
            if cached_events:
                all_events.extend(cached_events)
                cached_terms.append(search_term)
        
        if cached_terms:
            debug.log(f"Found cached events for {len(cached_terms)} terms: {', '.join(cached_terms)}", category="cache")
        
        return all_events 