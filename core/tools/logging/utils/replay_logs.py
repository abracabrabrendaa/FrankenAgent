#!/usr/bin/env python3
"""
Phase 3: Standalone Event Replay

- Reads JSONL logs
- Re-emits via logger.emit()
- Optional timing preservation
- Prints a final per-event-type summary
"""

import argparse
import json
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from core.tools.logging.core.manager import get_logger

def replay_log_events(
    file_path: str,
    filters: Optional[Dict[str, Any]],
    preserve_timing: bool,
    speed: float
) -> Counter:
    """
    Reads each line from file_path (JSONL), applies filters, and re-emits events.
    If preserve_timing is True, sleeps between events based on their timestamp diff
    divided by speed.
    Returns a Counter mapping event_type -> count.
    """
    logger = get_logger()
    summary = Counter()
    last_ts: Optional[float] = None

    with open(file_path, "r") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue

            try:
                event = json.loads(line)
            except json.JSONDecodeError as e:
                print(f"[Line {line_num}] JSON parse error: {e}", file=sys.stderr)
                continue

            # Apply filters (workflow_name, agent_name, session_id, event_type)
            if filters and not all(event.get(k) == v for k, v in filters.items()):
                continue

            # Normalize event_type & payload
            if "payload" in event and "kind" in event["payload"]:
                evt_type = event["payload"]["kind"]
                payload = {
                    k: v for k, v in event["payload"].items()
                    if k not in {"kind", "schema_version", "timestamp"}
                }
            else:
                evt_type = (
                    event.get("event_type")
                    or event.get("kind")
                    or event.get("type")
                )
                payload = {
                    k: v for k, v in event.items()
                    if k not in {"event_type", "kind", "type", "timestamp", "schema_version"}
                }

            # Handle timing
            if preserve_timing:
                raw_ts = event.get("timestamp")
                try:
                    # assume ISO8601
                    curr_ts = datetime.fromisoformat(raw_ts).timestamp()
                except Exception:
                    curr_ts = None

                if last_ts is not None and curr_ts is not None:
                    delta = (curr_ts - last_ts) / max(speed, 0.01)
                    if delta > 0:
                        time.sleep(delta)
                if curr_ts is not None:
                    last_ts = curr_ts

            # Re-emit and tally
            logger.emit(evt_type, **payload)
            summary[evt_type] += 1

    return summary

def main():
    parser = argparse.ArgumentParser(
        description="Phase 3: Standalone Event Replay with timing & summary"
    )
    parser.add_argument("log_file", help="Path to JSONL log file")
    parser.add_argument("--workflow", help="Filter by workflow_name")
    parser.add_argument("--agent", help="Filter by agent_name")
    parser.add_argument("--session", help="Filter by session_id")
    parser.add_argument("--event-type", help="Filter by event_type")
    parser.add_argument(
        "--preserve-timing",
        action="store_true",
        help="Replay respecting original timestamps",
    )
    parser.add_argument(
        "--speed",
        type=float,
        default=1.0,
        help="Speed multiplier for timing (e.g. 2.0 = twice as fast)",
    )
    args = parser.parse_args()

    if not Path(args.log_file).exists():
        print(f"Error: log file not found: {args.log_file}", file=sys.stderr)
        sys.exit(1)

    # Build filter dict
    filters: Dict[str, Any] = {}
    if args.workflow:
        filters["workflow_name"] = args.workflow
    if args.agent:
        filters["agent_name"] = args.agent
    if args.session:
        filters["session_id"] = args.session
    if args.event_type:
        filters["event_type"] = args.event_type or args.event_type

    print(f"Replaying {args.log_file}")
    if filters:
        print(f"  Filters: {filters}")
    if args.preserve_timing:
        print(f"  Preserving timing at {args.speed}× speed")

    summary = replay_log_events(
        args.log_file,
        filters or None,
        args.preserve_timing,
        args.speed,
    )

    # Print summary
    total = sum(summary.values())
    print(f"\nReplayed {total} events")
    for evt, cnt in summary.most_common():
        print(f"  {evt}: {cnt}")

if __name__ == "__main__":
    main()
