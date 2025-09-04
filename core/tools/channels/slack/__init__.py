#!/usr/bin/env python3
"""
Slack Channel Package - Slack-specific channel adapter
"""

from core.tools.channels.slack.adapter import SlackAdapter
from core.tools.channels.slack.events_handler import SlackEventsHandler, register_slack_events_endpoint

__all__ = ['SlackAdapter', 'SlackEventsHandler', 'register_slack_events_endpoint'] 