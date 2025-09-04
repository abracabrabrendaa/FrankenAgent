#!/usr/bin/env python3
"""
Script to read and format rogue_trace.jsonl files in a human-readable way.
This script parses JSON lines and presents the trace information in a clear, organized format.
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional


def format_timestamp(ts: str) -> str:
    """Format timestamp for better readability."""
    try:
        dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
        return dt.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
    except (ValueError, TypeError):
        return ts


def format_stack_trace(stack: List[Dict[str, Any]]) -> str:
    """Format stack trace in a readable way."""
    if not stack:
        return "No stack trace"
    
    formatted = []
    for i, frame in enumerate(stack):
        file_path = frame.get('file', 'Unknown file')
        line = frame.get('line', '?')
        func = frame.get('func', 'Unknown function')
        code = frame.get('code', 'No code')
        
        # Extract just the filename from the full path
        filename = Path(file_path).name
        
        formatted.append(f"  {i+1:2d}. {filename}:{line} in {func}")
        formatted.append(f"      {code}")
    
    return '\n'.join(formatted)


def format_event(event: Dict[str, Any]) -> str:
    """Format a single trace event."""
    ts = format_timestamp(event.get('ts', 'Unknown time'))
    event_type = event.get('type', 'Unknown type')
    
    # Header
    result = [f"\n{'='*80}"]
    result.append(f"Time: {ts}")
    result.append(f"Type: {event_type}")
    result.append(f"{'='*80}")
    
    # Handle different event types
    if event_type == 'tracer_enabled':
        result.append(f"Project Root: {event.get('project_root', 'Unknown')}")
        result.append(f"Trace File: {event.get('trace_file', 'Unknown')}")
    
    elif event_type == 'print_call':
        args_preview = event.get('args_preview', 'No args')
        kwargs = event.get('kwargs', {})
        result.append(f"Print Call: {args_preview}")
        if kwargs:
            result.append(f"Keyword Args: {json.dumps(kwargs, indent=2)}")
        
        # Show top frame info
        top_frame = event.get('top_frame', {})
        if top_frame:
            result.append(f"\nTop Frame:")
            file_path = top_frame.get('file', 'Unknown file')
            line = top_frame.get('line', '?')
            func = top_frame.get('func', 'Unknown function')
            code = top_frame.get('code', 'No code')
            filename = Path(file_path).name
            result.append(f"  File: {filename}:{line}")
            result.append(f"  Function: {func}")
            result.append(f"  Code: {code}")
    
    elif event_type == 'stream_write':
        stream = event.get('stream', 'Unknown stream')
        text = event.get('text', 'No text')
        result.append(f"Stream: {stream}")
        result.append(f"Text: {repr(text)}")
    
    # Show stack trace if available
    stack = event.get('stack', [])
    if stack:
        result.append(f"\nStack Trace:")
        result.append(format_stack_trace(stack))
    
    return '\n'.join(result)


def read_trace_file(file_path: str) -> List[Dict[str, Any]]:
    """Read and parse the trace file."""
    events = []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    event = json.loads(line)
                    events.append(event)
                except json.JSONDecodeError as e:
                    print(f"Warning: Invalid JSON on line {line_num}: {e}")
                    print(f"Line content: {line[:100]}...")
                    continue
    
    except FileNotFoundError:
        print(f"Error: File '{file_path}' not found.")
        return []
    except Exception as e:
        print(f"Error reading file: {e}")
        return []
    
    return events


def filter_events(events: List[Dict[str, Any]], 
                  event_types: Optional[List[str]] = None,
                  search_text: Optional[str] = None) -> List[Dict[str, Any]]:
    """Filter events based on type or search text."""
    filtered = events
    
    if event_types:
        filtered = [e for e in filtered if e.get('type') in event_types]
    
    if search_text:
        filtered = [e for e in filtered if search_text.lower() in str(e).lower()]
    
    return filtered


def print_summary(events: List[Dict[str, Any]]):
    """Print a summary of the trace events."""
    if not events:
        print("No events found.")
        return
    
    print(f"\n{'='*80}")
    print("TRACE SUMMARY")
    print(f"{'='*80}")
    
    # Count by type
    type_counts = {}
    for event in events:
        event_type = event.get('type', 'Unknown')
        type_counts[event_type] = type_counts.get(event_type, 0) + 1
    
    print(f"Total Events: {len(events)}")
    print(f"Event Types:")
    for event_type, count in sorted(type_counts.items()):
        print(f"  {event_type}: {count}")
    
    # Time range
    timestamps = [e.get('ts') for e in events if e.get('ts')]
    if timestamps:
        try:
            # Filter out None values and ensure we have valid timestamps
            valid_timestamps = [ts for ts in timestamps if ts is not None]
            if valid_timestamps:
                start_time = min(valid_timestamps)
                end_time = max(valid_timestamps)
                print(f"\nTime Range:")
                print(f"  Start: {format_timestamp(start_time)}")
                print(f"  End:   {format_timestamp(end_time)}")
        except Exception:
            pass


def main():
    """Main function."""
    if len(sys.argv) < 2:
        print("Usage: python read_rogue_trace.py <trace_file> [options]")
        print("\nOptions:")
        print("  --types <type1,type2,...>  Filter by event types")
        print("  --search <text>            Search for text in events")
        print("  --summary                  Show only summary")
        print("  --help                     Show this help")
        return
    
    file_path = sys.argv[1]
    
    # Parse options
    event_types = None
    search_text = None
    show_summary_only = False
    
    i = 2
    while i < len(sys.argv):
        if sys.argv[i] == '--types' and i + 1 < len(sys.argv):
            event_types = sys.argv[i + 1].split(',')
            i += 2
        elif sys.argv[i] == '--search' and i + 1 < len(sys.argv):
            search_text = sys.argv[i + 1]
            i += 2
        elif sys.argv[i] == '--summary':
            show_summary_only = True
            i += 1
        elif sys.argv[i] == '--help':
            print("Usage: python read_rogue_trace.py <trace_file> [options]")
            print("\nOptions:")
            print("  --types <type1,type2,...>  Filter by event types")
            print("  --search <text>            Search for text in events")
            print("  --summary                  Show only summary")
            print("  --help                     Show this help")
            return
        else:
            print(f"Unknown option: {sys.argv[i]}")
            return
    
    # Read and process the trace file
    print(f"Reading trace file: {file_path}")
    events = read_trace_file(file_path)
    
    if not events:
        print("No events found in the trace file.")
        return
    
    # Apply filters
    if event_types or search_text:
        events = filter_events(events, event_types, search_text)
        print(f"Filtered to {len(events)} events")
    
    # Show summary
    print_summary(events)
    
    if show_summary_only:
        return
    
    # Show detailed events
    print(f"\n{'='*80}")
    print("DETAILED EVENTS")
    print(f"{'='*80}")
    
    for i, event in enumerate(events, 1):
        print(f"\nEvent {i}/{len(events)}")
        print(format_event(event))


if __name__ == "__main__":
    main()
