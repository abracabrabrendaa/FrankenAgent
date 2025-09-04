# crew_core/event_search_config.py
"""
Configuration for event search strategy
Keeps business logic separate from generic tools
"""

# High-value platform searches (site-specific)
SITE_SPECIFIC_SEARCHES = [
    "site:marsdd.com events startup fintech scaling",
    "site:oneeleven.com events growth funding corporate",
    "site:techtoronto.org events startup founder",
    "site:startupheretoronto.com events funding GTM",
    "site:dmz.torontomu.ca events accelerator pitch",
    "site:startupgrind.com/toronto events founder scaling",
    "site:lu.ma startup founder Toronto",
    "site:10times.com Toronto fintech startup conference",
    "site:conferenceindex.org Toronto AI automation fintech"
]

# Open searches for broader discovery
OPEN_SEARCHES = [
    "startup pitch event Toronto July 2025",
    "founder networking Toronto fintech VC",
    "M&A startup event Toronto corporate acquisition",
    "investor meetup Toronto scaling GTM",
    "tech conference Toronto startup founder",
    "fintech startup event Toronto July",
    "VC pitch event Toronto startup",
    "corporate startup collaboration Toronto"
]

# Fallback search to ensure we reach target count
FALLBACK_SEARCH = "startup founder VC investor M&A fintech event Toronto July 2025"

# Search configuration
SEARCH_CONFIG = {
    "target_results": 20,
    "site_specific_limit": 8,
    "open_search_limit": 8,
    "fallback_limit": 4,
    "results_per_search": 3,
    "geographic_location": "ca",  # Canada
    "language": "en"
}

# Keywords to look for in event titles/descriptions
RELEVANT_KEYWORDS = [
    "startup", "founder", "pitch", "funding", "VC", "investor",
    "M&A", "acquisition", "fintech", "scaling", "GTM", "corporate"
] 