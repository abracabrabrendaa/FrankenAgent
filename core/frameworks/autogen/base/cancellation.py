"""
Cancellation token for AutoGen compatibility.

This module provides a simple cancellation token implementation
that matches AutoGen's expected interface.
"""

import asyncio

class CancellationToken:
    """Simple cancellation token for AutoGen compatibility."""
    
    def __init__(self) -> None:
        self._cancelled = False
    
    def cancel(self) -> None:
        """Cancel the token."""
        self._cancelled = True
    
    @property
    def is_cancelled(self) -> bool:
        """Check if the token is cancelled."""
        return self._cancelled
    
    def link_future(self, future: asyncio.Future) -> None:
        """Link this token to a future for automatic cancellation."""
        if self._cancelled:
            future.cancel()
        else:
            # Simple implementation - in real AutoGen this would be more sophisticated
            pass 