import os
import json
import time
import functools
from hashlib import sha256
from typing import Optional, Dict, Any, Callable
from pathlib import Path
from core.tools.logging.config import get_logger

logger = get_logger()

# Configurable cache directory - can be overridden
CACHE_DIR = os.getenv("CACHE_DIR", ".cache")
os.makedirs(CACHE_DIR, exist_ok=True)

class SimpleCache:
    """
    Simple file-based cache with TTL support.
    
    Usage:
        cache = SimpleCache("cache/")
        cache.set("llm_response", response_data, ttl=3600)  # 1 hour
        data = cache.get("llm_response")
    """
    
    def __init__(self, cache_dir: str = "cache/", default_ttl: int = 3600):
        self.cache_dir = Path(cache_dir)
        self.default_ttl = default_ttl
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.stats = {"hits": 0, "misses": 0, "sets": 0, "deletes": 0}
    
    def _get_cache_path(self, key: str) -> Path:
        """Get the file path for a cache key"""
        # Hash the key for safe filename
        key_hash = sha256(key.encode()).hexdigest()
        return self.cache_dir / f"{key_hash}.json"
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """
        Set a value in the cache with optional TTL.
        
        Args:
            key: Cache key
            value: Value to cache (must be JSON serializable)
            ttl: Time to live in seconds (default: self.default_ttl)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            ttl = ttl or self.default_ttl
            expires_at = time.time() + ttl
            
            cache_data = {
                "value": value,
                "expires_at": expires_at,
                "created_at": time.time(),
                "key": key
            }
            
            cache_path = self._get_cache_path(key)
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=2)
            
            self.stats["sets"] += 1
            return True
            
        except Exception as e:
            logger.debug(f"Cache set error for key '{key}': {e}")
            return False
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get a value from the cache.
        
        Args:
            key: Cache key
            default: Default value if key not found or expired
            
        Returns:
            Cached value or default
        """
        try:
            cache_path = self._get_cache_path(key)
            
            if not cache_path.exists():
                self.stats["misses"] += 1
                return default
            
            with open(cache_path, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)
            
            # Check if expired
            if time.time() > cache_data["expires_at"]:
                self.delete(key)
                self.stats["misses"] += 1
                return default
            
            self.stats["hits"] += 1
            return cache_data["value"]
            
        except Exception as e:
            logger.debug(f"Cache get error for key '{key}': {e}")
            self.stats["misses"] += 1
            return default
    
    def delete(self, key: str) -> bool:
        """Delete a key from the cache"""
        try:
            cache_path = self._get_cache_path(key)
            if cache_path.exists():
                cache_path.unlink()
                self.stats["deletes"] += 1
                return True
            return False
        except Exception as e:
            logger.debug(f"Cache delete error for key '{key}': {e}")
            return False
    
    def clear(self) -> bool:
        """Clear all cache entries"""
        try:
            for cache_file in self.cache_dir.glob("*.json"):
                cache_file.unlink()
            self.stats = {"hits": 0, "misses": 0, "sets": 0, "deletes": 0}
            return True
        except Exception as e:
            logger.debug(f"Cache clear error: {e}")
            return False
    
    def cleanup_expired(self) -> int:
        """Remove all expired cache entries"""
        cleaned = 0
        try:
            for cache_file in self.cache_dir.glob("*.json"):
                try:
                    with open(cache_file, 'r', encoding='utf-8') as f:
                        cache_data = json.load(f)
                    
                    if time.time() > cache_data["expires_at"]:
                        cache_file.unlink()
                        cleaned += 1
                except:
                    # Corrupted file, remove it
                    cache_file.unlink()
                    cleaned += 1
        except Exception as e:
            logger.debug(f"Cache cleanup error: {e}")
        
        return cleaned
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        total_requests = self.stats["hits"] + self.stats["misses"]
        hit_rate = (self.stats["hits"] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            **self.stats,
            "hit_rate": f"{hit_rate:.1f}%",
            "cache_dir": str(self.cache_dir),
            "cache_size": len(list(self.cache_dir.glob("*.json")))
        }
    
    def exists(self, key: str) -> bool:
        """Check if a key exists and is not expired"""
        return self.get(key) is not None

# Global cache instance for easy access
global_cache = SimpleCache("cache/")

def _key_to_path(name: str) -> str:
    """Generate a safe hashed filepath from a cache key."""
    key_hash = sha256(name.encode()).hexdigest()
    return os.path.join(CACHE_DIR, f"{key_hash}.json")

def read_from_cache(key: str, ttl: Optional[int] = None):
    """
    Read from cache with optional TTL check.
    
    Args:
        key: Cache key
        ttl: Time to live in seconds. If None, no expiration check.
    
    Returns:
        Cached value if found and not expired, None otherwise
    """
    path = _key_to_path(key)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            # Check if TTL is specified and if data has timestamp
            if ttl is not None and "timestamp" in data:
                current_time = time.time()
                if current_time - data["timestamp"] > ttl:
                    # Cache expired, remove the file
                    os.remove(path)
                    return None
            
            return data.get("value")
        except (json.JSONDecodeError, KeyError):
            # Corrupted cache file, remove it
            try:
                os.remove(path)
            except:
                pass
            return None
    return None

def write_to_cache(key: str, value, ttl: Optional[int] = None):
    """
    Write to cache with optional TTL.
    
    Args:
        key: Cache key
        value: Value to cache
        ttl: Time to live in seconds. If None, no expiration.
    """
    path = _key_to_path(key)
    data = {
        "value": value,
        "timestamp": time.time()
    }
    
    if ttl is not None:
        data["ttl"] = ttl
    
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def cache_exists(key: str, ttl: Optional[int] = None) -> bool:
    """
    Check if cache exists and is not expired.
    
    Args:
        key: Cache key
        ttl: Time to live in seconds. If None, no expiration check.
    
    Returns:
        True if cache exists and is not expired, False otherwise
    """
    return read_from_cache(key, ttl) is not None

def clear_expired_cache():
    """Remove all expired cache entries."""
    if not os.path.exists(CACHE_DIR):
        return
    
    current_time = time.time()
    removed_count = 0
    
    for filename in os.listdir(CACHE_DIR):
        if filename.endswith('.json'):
            filepath = os.path.join(CACHE_DIR, filename)
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                # Check if file has TTL and is expired
                if "ttl" in data and "timestamp" in data:
                    if current_time - data["timestamp"] > data["ttl"]:
                        os.remove(filepath)
                        removed_count += 1
            except (json.JSONDecodeError, KeyError):
                # Corrupted file, remove it
                try:
                    os.remove(filepath)
                    removed_count += 1
                except:
                    pass
    
    return removed_count

# New utility functions for easy caching in workflows

def get_cache_stats() -> Dict[str, Any]:
    """Get cache statistics for metadata."""
    try:
        cache_dir = Path(".cache")
        if cache_dir.exists():
            cache_files = list(cache_dir.glob("*.json"))
            total_size = sum(f.stat().st_size for f in cache_files)
            return {
                "cache_files": len(cache_files),
                "total_size_bytes": total_size,
                "cache_dir": str(cache_dir.absolute())
            }
        else:
            return {"cache_files": 0, "total_size_bytes": 0, "cache_dir": "none"}
    except Exception as e:
        # Log the error but don't return error dict - let it bubble up
        logger.error(f"Cache stats error: {e}")
        return {"cache_files": 0, "total_size_bytes": 0, "cache_dir": "error"}

def generate_cache_key(node_name: str, inputs: Dict[str, Any], strategy: str = "input_hash", content_fields: Optional[list] = None) -> str:
    """
    Generate a cache key for a node with given inputs.
    
    Args:
        node_name: Name of the node
        inputs: Input data for the node
        strategy: Cache key strategy ("input_hash", "content_hash")
        content_fields: Fields to include in content_hash strategy
    
    Returns:
        Cache key string
    """
    if strategy == "input_hash":
        input_str = json.dumps(inputs, sort_keys=True)
        input_hash = sha256(input_str.encode()).hexdigest()[:16]
        return f"cache_{node_name}_{input_hash}"
    elif strategy == "content_hash" and content_fields:
        content_data = {}
        for field in content_fields:
            if field in inputs:
                content_data[field] = inputs[field]
        content_str = json.dumps(content_data, sort_keys=True)
        content_hash = sha256(content_str.encode()).hexdigest()[:16]
        return f"cache_{node_name}_{content_hash}"
    else:
        # Default to input hash
        input_str = json.dumps(inputs, sort_keys=True)
        input_hash = sha256(input_str.encode()).hexdigest()[:16]
        return f"cache_{node_name}_{input_hash}"

def cache_result(node_name: str, inputs: Dict[str, Any], func: Callable, ttl: int = 86400, 
                strategy: str = "input_hash", content_fields: Optional[list] = None):
    """
    Execute a function with caching. If cache hit, return cached result. If miss, execute function and cache result.
    
    Args:
        node_name: Name of the node for cache key generation
        inputs: Input data for cache key generation
        func: Function to execute if cache miss
        ttl: Time to live in seconds
        strategy: Cache key strategy
        content_fields: Fields to include in content_hash strategy
    
    Returns:
        Tuple of (result, cache_status) where cache_status is "hit" or "miss"
    """
    cache_key = generate_cache_key(node_name, inputs, strategy, content_fields)
    
    # Check cache first
    cached_value = read_from_cache(cache_key, ttl)
    if cached_value is not None:
        logger.debug(f"🎯 Cache HIT for {node_name}: {cache_key[:20]}...")
        return cached_value, "hit"
    
    # Cache miss - execute function
    logger.debug(f"🔄 Cache MISS for {node_name}: {cache_key[:20]}...")
    result = func()
    
    # Store result in cache
    write_to_cache(cache_key, result, ttl)
    logger.debug(f"💾 Stored result in cache: {cache_key[:20]}...")
    
    return result, "miss"

async def cache_result_async(node_name: str, inputs: Dict[str, Any], func: Callable, ttl: int = 86400,
                           strategy: str = "input_hash", content_fields: Optional[list] = None):
    """
    Async version of cache_result for async functions.
    
    Args:
        node_name: Name of the node for cache key generation
        inputs: Input data for cache key generation
        func: Async function to execute if cache miss
        ttl: Time to live in seconds
        strategy: Cache key strategy
        content_fields: Fields to include in content_hash strategy
    
    Returns:
        Tuple of (result, cache_status) where cache_status is "hit" or "miss"
    """
    cache_key = generate_cache_key(node_name, inputs, strategy, content_fields)
    
    # Check cache first
    cached_value = read_from_cache(cache_key, ttl)
    if cached_value is not None:
        logger.debug(f"🎯 Cache HIT for {node_name}: {cache_key[:20]}...")
        logger.debug(f"🔍 [DEBUG] Cached result type: {type(cached_value)}")
        if isinstance(cached_value, dict):
            logger.debug(f"🔍 [DEBUG] Cached result keys: {list(cached_value.keys())}")
            for key, value in cached_value.items():
                if isinstance(value, str):
                    logger.debug(f"🔍 [DEBUG] Cached {key}: {value[:100]}...")
                else:
                    logger.debug(f"🔍 [DEBUG] Cached {key}: {type(value).__name__}")
        
        # Add cache metadata to the result
        if isinstance(cached_value, dict):
            cached_value[f"{node_name}_cache_status"] = "hit"
            cached_value[f"{node_name}_cache_key"] = cache_key
            cached_value[f"{node_name}_cache_stats"] = get_cache_stats()
        
        return cached_value, "hit"
    
    # Cache miss - execute async function
    logger.debug(f"🔄 Cache MISS for {node_name}: {cache_key[:20]}...")
    result = await func()
    
    # Debug: Log what we're about to cache
    logger.debug(f"🔍 [DEBUG] About to cache result type: {type(result)}")
    if isinstance(result, dict):
        logger.debug(f"🔍 [DEBUG] Result keys to cache: {list(result.keys())}")
        for key, value in result.items():
            if isinstance(value, str):
                logger.debug(f"🔍 [DEBUG] Caching {key}: {value[:100]}...")
            else:
                logger.debug(f"🔍 [DEBUG] Caching {key}: {type(value).__name__}")
    
    # Add cache metadata to the result
    if isinstance(result, dict):
        result[f"{node_name}_cache_status"] = "miss"
        result[f"{node_name}_cache_key"] = cache_key
        result[f"{node_name}_cache_stats"] = get_cache_stats()
    
    # Store result in cache
    write_to_cache(cache_key, result, ttl)
    logger.debug(f"💾 Stored result in cache: {cache_key[:20]}...")
    
    return result, "miss"

def with_cache(ttl: int = 86400, strategy: str = "input_hash", content_fields: Optional[list] = None):
    """
    Decorator to add caching to any function.
    
    Args:
        ttl: Time to live in seconds
        strategy: Cache key strategy
        content_fields: Fields to include in content_hash strategy
    
    Returns:
        Decorated function with caching
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(node_name: str, inputs: Dict[str, Any], *args, **kwargs):
            return cache_result(node_name, inputs, lambda: func(node_name, inputs, *args, **kwargs), 
                              ttl, strategy, content_fields)
        return wrapper
    return decorator

def with_cache_async(ttl: int = 86400, strategy: str = "input_hash", content_fields: Optional[list] = None):
    """
    Decorator to add caching to any async function.
    
    Args:
        ttl: Time to live in seconds
        strategy: Cache key strategy
        content_fields: Fields to include in content_hash strategy
    
    Returns:
        Decorated async function with caching
    """
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(node_name: str, inputs: Dict[str, Any], *args, **kwargs):
            return await cache_result_async(node_name, inputs, lambda: func(node_name, inputs, *args, **kwargs), 
                                          ttl, strategy, content_fields)
        return wrapper
    return decorator

def cache_result_decorator(key: str, ttl: int = 3600):
    """
    Decorator to cache function results using SimpleCache.
    
    Usage:
        @cache_result_decorator("my_function", ttl=1800)
        def expensive_function(param1, param2):
            return complex_calculation(param1, param2)
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Create cache key from function name and arguments
            cache_key = f"{func.__name__}:{hash(str(args) + str(sorted(kwargs.items())))}"
            
            # Try to get from cache
            cached_result = global_cache.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            global_cache.set(cache_key, result, ttl)
            return result
        return wrapper
    return decorator
