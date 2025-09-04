#!/usr/bin/env python3
"""
Single-Flight Guard - Prevents concurrent runs per thread

Real systems often fire two requests in parallel. This enforces a per-thread lock
so only one run or resume is in flight at a time.

Uses Redis SETNX with TTL in production, asyncio.Lock in development.
"""

import asyncio
import time
from typing import Optional, Dict, Any
from core.tools.logging.utils.debug import debug


class LockManager:
    """Manages per-thread locks to prevent concurrent workflow execution"""
    
    def __init__(self, redis=None):
        """Initialize with optional Redis client"""
        self.redis = redis
        self._local_locks: Dict[str, asyncio.Lock] = {}
        self._lock_holder: Dict[str, float] = {}  # thread_id -> acquire_time
    
    async def acquire(self, key: str, ttl: int = 15) -> bool:
        """
        Acquire a lock for a key (thread_id)
        
        Args:
            key: Lock key (usually thread_id)
            ttl: Time-to-live in seconds
            
        Returns:
            True if lock acquired, False if already held
        """
        if self.redis:
            # Production: use Redis SETNX with TTL
            return await self._acquire_redis(key, ttl)
        else:
            # Development: use asyncio.Lock
            return await self._acquire_local(key, ttl)
    
    async def release(self, key: str) -> None:
        """Release a lock for a key"""
        if self.redis:
            await self._release_redis(key)
        else:
            await self._release_local(key)
    
    async def _acquire_redis(self, key: str, ttl: int) -> bool:
        """Acquire lock using Redis SETNX with TTL"""
        try:
            # Use SET with NX (only if not exists) and EX (expire)
            result = await self.redis.set(key, "1", ex=ttl, nx=True)
            acquired = result is True
            
            if acquired:
                debug.log(
                    "Redis lock acquired",
                    category="lock_manager",
                    key=key,
                    ttl=ttl
                )
            else:
                debug.log(
                    "Redis lock acquisition blocked",
                    category="lock_manager",
                    key=key,
                    reason="already_held"
                )
            
            return acquired
            
        except Exception as e:
            debug.log(
                "Redis lock acquisition failed",
                category="lock_manager",
                key=key,
                error=str(e)
            )
            # Fall back to local lock on Redis failure
            return await self._acquire_local(key, ttl)
    
    async def _release_redis(self, key: str) -> None:
        """Release Redis lock"""
        try:
            await self.redis.delete(key)
            debug.log(
                "Redis lock released",
                category="lock_manager",
                key=key
            )
        except Exception as e:
            debug.log(
                "Redis lock release failed",
                category="lock_manager",
                key=key,
                error=str(e)
            )
    
    async def _acquire_local(self, key: str, ttl: int) -> bool:
        """Acquire lock using local asyncio.Lock with TTL"""
        # Clean up expired locks
        await self._cleanup_expired_locks()
        
        # Check if lock is already held
        if key in self._local_locks:
            return False
        
        # Create new lock and acquire it
        lock = asyncio.Lock()
        self._local_locks[key] = lock
        self._lock_holder[key] = time.time()
        
        # Acquire the lock (should always succeed for new locks)
        acquired = await lock.acquire()
        
        if acquired:
            debug.log(
                "Local lock acquired",
                category="lock_manager",
                key=key,
                ttl=ttl
            )
        else:
            debug.log(
                "Local lock acquisition failed",
                category="lock_manager",
                key=key,
                reason="lock_acquire_failed"
            )
        
        return acquired
    
    async def _release_local(self, key: str) -> None:
        """Release local lock"""
        if key in self._local_locks:
            lock = self._local_locks[key]
            if lock.locked():
                lock.release()
            
            del self._local_locks[key]
            if key in self._lock_holder:
                del self._lock_holder[key]
            
            debug.log(
                "Local lock released",
                category="lock_manager",
                key=key
            )
    
    async def _cleanup_expired_locks(self) -> None:
        """Remove expired local locks"""
        now = time.time()
        expired_keys = []
        
        for key, acquire_time in self._lock_holder.items():
            if now - acquire_time > 15:  # Default TTL
                expired_keys.append(key)
        
        for key in expired_keys:
            await self._release_local(key)
            debug.log(
                "Expired local lock cleaned up",
                category="lock_manager",
                key=key,
                age_seconds=now - self._lock_holder.get(key, now)
            )
    
    async def is_locked(self, key: str) -> bool:
        """Check if a key is currently locked"""
        if self.redis:
            try:
                exists = await self.redis.exists(key)
                return bool(exists)
            except Exception:
                # Fall back to local check on Redis failure
                return key in self._local_locks
        else:
            return key in self._local_locks
    
    def get_lock_info(self) -> Dict[str, Any]:
        """Get information about all current locks (for debugging)"""
        info = {
            "local_locks": len(self._local_locks),
            "lock_holder_count": len(self._lock_holder),
            "local_keys": list(self._local_locks.keys()),
            "holder_keys": list(self._lock_holder.keys())
        }
        
        if self.redis:
            info["redis_available"] = True
        else:
            info["redis_available"] = False
        
        return info


# Global lock manager instance
_lock_manager: Optional[LockManager] = None


def get_lock_manager() -> LockManager:
    """Get global lock manager instance"""
    global _lock_manager
    if _lock_manager is None:
        _lock_manager = LockManager()
    return _lock_manager


def set_lock_manager(manager: LockManager) -> None:
    """Set global lock manager instance (for testing/injection)"""
    global _lock_manager
    _lock_manager = manager


from contextlib import asynccontextmanager

@asynccontextmanager
async def with_thread_lock(thread_id: str, ttl: int = 15):
    """
    Context manager for acquiring thread lock
    
    Usage:
        async with with_thread_lock(thread_id):
            # Only one execution allowed per thread_id
            await run_workflow(...)
    """
    manager = get_lock_manager()
    
    if not await manager.acquire(thread_id, ttl):
        debug.log(
            "CONCURRENT_CALL_BLOCKED",
            category="lock_manager",
            thread_id=thread_id,
            reason="lock_already_held"
        )
        raise RuntimeError(f"Thread {thread_id} is already executing")
    
    try:
        yield
    finally:
        await manager.release(thread_id)
