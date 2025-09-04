#!/usr/bin/env python3
"""
LG Runner V2 package: seam-oriented runner with clean boundaries.

This package is added alongside the existing LGWorkflowRunner to allow
opt-in testing without impacting current imports.
"""

from .runner import LGRunnerV2  # re-export primary entry (DRY version)

__all__ = ["LGRunnerV2"]


