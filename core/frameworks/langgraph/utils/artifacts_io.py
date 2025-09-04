#!/usr/bin/env python3
"""
Artifact I/O Utilities - Handle artifact resolution at tool boundaries
"""

from typing import Dict, Any, List
from core.frameworks.langgraph.utils.artifact_store import UnifiedArtifactStore


def is_artifact_ref(x: str) -> bool:
    """Check if a string is an artifact reference"""
    return isinstance(x, str) and x.startswith("artifact://")


def resolve_text(x: str, store: UnifiedArtifactStore) -> str:
    """Resolve a single artifact reference to its text content"""
    if is_artifact_ref(x):
        artifact_id = x.removeprefix("artifact://")
        return store.get_text(artifact_id)
    return x


def resolve_inplace(obj: Dict[str, Any], keys_to_resolve: List[str], store: UnifiedArtifactStore) -> Dict[str, Any]:
    """
    Resolve artifact references in-place for selected keys in a dict-like object.
    
    Args:
        obj: Dictionary to modify in-place
        keys_to_resolve: List of keys that should be resolved
        store: Artifact store instance
        
    Returns:
        Modified object (same reference)
    """
    for k in keys_to_resolve:
        if k in obj:
            v = obj[k]
            if isinstance(v, list):
                # Resolve each item in the list
                obj[k] = [resolve_text(i, store) if is_artifact_ref(i) else i for i in v]
            elif isinstance(v, dict):
                # Recursively resolve nested dicts
                obj[k] = resolve_nested_artifacts(v, store)
            elif is_artifact_ref(v):
                # Direct artifact reference
                obj[k] = resolve_text(v, store)
            # Non-artifact values left unchanged
    
    return obj


def resolve_nested_artifacts(obj: Any, store: UnifiedArtifactStore) -> Any:
    """
    Recursively resolve all artifact references in a nested data structure.
    
    Args:
        obj: Data structure to resolve
        store: Artifact store instance
        
    Returns:
        Resolved data structure
    """
    if isinstance(obj, dict):
        result = {}
        for k, v in obj.items():
            if is_artifact_ref(v):
                result[k] = resolve_text(v, store)
            elif isinstance(v, (dict, list)):
                result[k] = resolve_nested_artifacts(v, store)
            else:
                result[k] = v
        return result
    elif isinstance(obj, list):
        return [resolve_nested_artifacts(item, store) for item in obj]
    else:
        return obj


def resolve_article_content(article: Dict[str, Any], store: UnifiedArtifactStore) -> Dict[str, Any]:
    """
    Specialized resolver for RSS articles that may have content_ref fields.
    
    Args:
        article: Article dictionary
        store: Artifact store instance
        
    Returns:
        Article with resolved content
    """
    if "content_ref" in article and is_artifact_ref(article["content_ref"]):
        article["content"] = resolve_text(article["content_ref"], store)
        # Keep the ref for reference
    return article


def resolve_rss_entries(entries: List[Dict[str, Any]], store: UnifiedArtifactStore) -> List[Dict[str, Any]]:
    """
    Resolve artifact references in RSS entries list.
    
    Args:
        entries: List of RSS entry dictionaries
        store: Artifact store instance
        
    Returns:
        List with resolved entries
    """
    return [resolve_article_content(entry, store) for entry in entries]


def resolve_any(obj: Any, store: UnifiedArtifactStore) -> Any:
    """
    Universal resolver: recursively resolve any artifact references in a data structure.
    This is the main function used by the hybrid resolver.
    
    Args:
        obj: Any data structure (string, dict, list, etc.)
        store: Artifact store instance
        
    Returns:
        Resolved data structure with artifact references replaced by actual content
    """
    if isinstance(obj, str) and obj.startswith("artifact://"):
        # Direct artifact reference
        artifact_id = obj.removeprefix("artifact://")
        content = store.get_text(artifact_id)
        
        # Try to parse as JSON if it looks like a container
        # This handles cases where entire containers were artifactized as JSON
        import json
        try:
            if content.startswith(('[', '{')):
                return json.loads(content)
        except (json.JSONDecodeError, ValueError):
            # If JSON parsing fails, return the raw content
            pass
        
        return content
    elif isinstance(obj, dict):
        # Recursively resolve dict values
        return {k: resolve_any(v, store) for k, v in obj.items()}
    elif isinstance(obj, list) and not isinstance(obj, (str, bytes, bytearray)):
        # Recursively resolve list items
        return [resolve_any(item, store) for item in obj]
    else:
        # Non-artifact value - return as-is
        return obj
