"""
Core constants for the unified workflow system
"""

# Import existing pattern definitions to avoid duplication
from core.frameworks.autogen.collaboration.patterns import PATTERN_MAP

# Supported workflow engines
ALLOWED_ENGINES = ["langgraph", "autogen"]

# Supported AutoGen collaboration patterns (from existing PATTERN_MAP)
ALLOWED_PATTERNS = list(PATTERN_MAP.keys())

# Schema versions
CURRENT_CONFIG_VERSION = 1 