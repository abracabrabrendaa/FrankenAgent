#!/usr/bin/env python3
"""
FileStore for HITL Audit System

Simple file-based storage for persistent HITL audit trails.
"""

import os
import json
from typing import Dict, Any, Optional, List


class FileStore:
    """File-based store implementation for persistent audit storage"""
    
    def __init__(self, directory: str):
        self.directory = directory
        os.makedirs(directory, exist_ok=True)
    
    def _get_events_file(self, thread_id: str) -> str:
        """Get path to events file for a thread"""
        return os.path.join(self.directory, f"{thread_id}_events.jsonl")
    
    def _get_state_file(self, thread_id: str) -> str:
        """Get path to state file for a thread"""
        return os.path.join(self.directory, f"{thread_id}_state.json")
    
    async def append(self, thread_id: str, record: Dict[str, Any]) -> None:
        """Append record to thread's event list"""
        events_file = self._get_events_file(thread_id)
        
        # Append event to JSONL file
        with open(events_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(record) + '\n')
    
    async def set(self, thread_id: str, data: Dict[str, Any]) -> None:
        """Set thread data"""
        state_file = self._get_state_file(thread_id)
        
        # Write state to JSON file
        with open(state_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
    
    async def get(self, thread_id: str) -> Optional[Dict[str, Any]]:
        """Get thread data"""
        state_file = self._get_state_file(thread_id)
        
        if os.path.exists(state_file):
            try:
                with open(state_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                return None
        return None
    
    async def all(self, thread_id: str) -> List[Dict[str, Any]]:
        """Get all events for thread"""
        events_file = self._get_events_file(thread_id)
        
        events = []
        if os.path.exists(events_file):
            try:
                with open(events_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            events.append(json.loads(line))
            except Exception:
                pass
        return events
