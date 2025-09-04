#!/usr/bin/env python3
"""
Lightweight Memory Indexing System
Provides fast lookups and search for the simple memory system.
"""

import json
import time
from typing import List, Dict, Any, Optional
from collections import defaultdict

class MemoryIndex:
    """
    Lightweight index for fast memory lookups.
    
    Usage:
        index = MemoryIndex()
        index.add_item("agent_event", {"agent": "coder", "action": "run"}, "event_123")
        results = index.search("coder", category="agent_event")
    """
    
    def __init__(self):
        self.category_index = defaultdict(list)  # category -> [item_ids]
        self.timestamp_index = defaultdict(list)  # timestamp_bucket -> [item_ids]
        self.text_index = defaultdict(list)      # word -> [item_ids]
        self.items = {}                          # item_id -> full_item
        self.stats = {"indexed_items": 0, "searches": 0}
    
    def add_item(self, category: str, data: Dict[str, Any], item_id: str, timestamp: Optional[float] = None):
        """Add an item to the index"""
        try:
            timestamp = timestamp or time.time()
            timestamp_bucket = int(timestamp // 3600)  # Hourly buckets
            
            # Store full item
            self.items[item_id] = {
                "id": item_id,
                "category": category,
                "data": data,
                "timestamp": timestamp
            }
            
            # Index by category
            self.category_index[category].append(item_id)
            
            # Index by timestamp bucket
            self.timestamp_index[timestamp_bucket].append(item_id)
            
            # Index by text content
            text_content = json.dumps(data, default=str).lower()
            words = set(word.strip('.,!?()[]{}":;') for word in text_content.split())
            for word in words:
                if len(word) > 2:  # Skip very short words
                    self.text_index[word].append(item_id)
            
            self.stats["indexed_items"] += 1
            
        except Exception as e:
            print(f"Index add error: {e}")
    
    def search(self, query: str = "", category: Optional[str] = None, 
               start_time: Optional[float] = None, end_time: Optional[float] = None,
               limit: int = 50) -> List[Dict[str, Any]]:
        """
        Search for items with various filters.
        
        Args:
            query: Text search query
            category: Filter by category
            start_time: Filter by start timestamp
            end_time: Filter by end timestamp
            limit: Maximum results to return
            
        Returns:
            List of matching items
        """
        self.stats["searches"] += 1
        
        # Start with all items
        candidate_ids = set(self.items.keys())
        
        # Filter by category
        if category:
            category_ids = set(self.category_index.get(category, []))
            candidate_ids &= category_ids
        
        # Filter by time range
        if start_time or end_time:
            time_filtered_ids = set()
            start_bucket = int(start_time // 3600) if start_time else 0
            end_bucket = int(end_time // 3600) if end_time else float('inf')
            
            for bucket, item_ids in self.timestamp_index.items():
                if start_bucket <= bucket <= end_bucket:
                    time_filtered_ids.update(item_ids)
            
            candidate_ids &= time_filtered_ids
        
        # Filter by text query
        if query:
            query_words = query.lower().split()
            text_filtered_ids = set()
            
            for word in query_words:
                if word in self.text_index:
                    text_filtered_ids.update(self.text_index[word])
            
            if text_filtered_ids:
                candidate_ids &= text_filtered_ids
        
        # Get results and sort by timestamp (newest first)
        results = []
        for item_id in candidate_ids:
            if item_id in self.items:
                results.append(self.items[item_id])
        
        # Sort by timestamp (newest first) and limit
        results.sort(key=lambda x: x["timestamp"], reverse=True)
        return results[:limit]
    
    def get_by_category(self, category: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get items by category"""
        item_ids = self.category_index.get(category, [])
        results = []
        
        for item_id in item_ids[-limit:]:  # Get most recent
            if item_id in self.items:
                results.append(self.items[item_id])
        
        return results
    
    def get_recent(self, hours: int = 24, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent items"""
        cutoff_time = time.time() - (hours * 3600)
        return self.search(start_time=cutoff_time, limit=limit)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get index statistics"""
        return {
            **self.stats,
            "total_items": len(self.items),
            "categories": len(self.category_index),
            "unique_words": len(self.text_index),
            "avg_items_per_category": len(self.items) / max(len(self.category_index), 1)
        }
    
    def cleanup_old_items(self, max_age_hours: int = 168):  # 1 week default
        """Remove old items from index"""
        cutoff_time = time.time() - (max_age_hours * 3600)
        cutoff_bucket = int(cutoff_time // 3600)
        
        # Find old items
        old_ids = set()
        for bucket, item_ids in self.timestamp_index.items():
            if bucket < cutoff_bucket:
                old_ids.update(item_ids)
        
        # Remove old items
        for item_id in old_ids:
            self._remove_item(item_id)
        
        return len(old_ids)
    
    def _remove_item(self, item_id: str):
        """Remove an item from all indexes"""
        if item_id not in self.items:
            return
        
        item = self.items[item_id]
        
        # Remove from category index
        category = item["category"]
        if category in self.category_index:
            self.category_index[category] = [id for id in self.category_index[category] if id != item_id]
        
        # Remove from timestamp index
        timestamp_bucket = int(item["timestamp"] // 3600)
        if timestamp_bucket in self.timestamp_index:
            self.timestamp_index[timestamp_bucket] = [id for id in self.timestamp_index[timestamp_bucket] if id != item_id]
        
        # Remove from text index
        text_content = json.dumps(item["data"], default=str).lower()
        words = set(word.strip('.,!?()[]{}":;') for word in text_content.split())
        for word in words:
            if len(word) > 2 and word in self.text_index:
                self.text_index[word] = [id for id in self.text_index[word] if id != item_id]
        
        # Remove from items
        del self.items[item_id]


# Global memory index instance
memory_index = MemoryIndex()

def index_memory_item(category: str, data: Dict[str, Any], item_id: str, timestamp: Optional[float] = None):
    """Helper function to index a memory item"""
    memory_index.add_item(category, data, item_id, timestamp) 