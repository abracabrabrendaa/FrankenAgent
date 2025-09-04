"""
Simple graceful shutdown handler for CLI applications
"""

import signal
import asyncio
from typing import Optional, Any

_shutdown_requested = False


def signal_handler(signum: int, frame: Any) -> None:
    """Handle shutdown signals gracefully"""
    global _shutdown_requested
    print(f"\n🔄 Received signal {signum}, initiating graceful shutdown...")
    _shutdown_requested = True


async def run_with_graceful_shutdown(coro, timeout: float = 30.0) -> Optional[Any]:
    """
    Run a coroutine with graceful shutdown handling.
    
    Args:
        coro: The coroutine to run
        timeout: Maximum time to wait for graceful shutdown
        
    Returns:
        The result of the coroutine, or None if shutdown was requested
    """
    global _shutdown_requested
    
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Create task for the main coroutine
        task = asyncio.create_task(coro)
        
        # Wait for completion or shutdown signal
        while not task.done() and not _shutdown_requested:
            try:
                await asyncio.wait_for(asyncio.shield(task), timeout=0.1)
            except asyncio.TimeoutError:
                continue
        
        if _shutdown_requested:
            print("⏳ Graceful shutdown requested, waiting for active operations to complete...")
            
            # Cancel the main task gracefully
            task.cancel()
            
            try:
                # Wait for task to complete cancellation (with timeout)
                await asyncio.wait_for(task, timeout=timeout)
            except asyncio.CancelledError:
                print("✅ Main task cancelled successfully")
            except asyncio.TimeoutError:
                print(f"⚠️ Task cancellation timed out after {timeout}s, forcing shutdown")
            
            # Give operations a moment to complete
            print("⏳ Allowing operations to complete...")
            await asyncio.sleep(2.0)
            
            return None
        else:
            # Task completed normally
            return await task
            
    except Exception as e:
        print(f"❌ Error during execution: {e}")
        raise
    finally:
        # Simple cleanup without complex task management
        if _shutdown_requested:
            print("⏳ Final cleanup phase...")
            # Give a moment for any remaining operations
            await asyncio.sleep(1.0)
