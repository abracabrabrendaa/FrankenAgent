#!/usr/bin/env python3
"""
Data Transformation Registry - Centralized registry for all data transformation functions
"""

from typing import Any, Dict, List, Optional, Callable
from urllib.parse import urlparse

class BaseTransformation:
    """Base class for all data transformation functions"""
    
    def transform(self, value: Any, **kwargs) -> Any:
        """Transform the input value"""
        raise NotImplementedError
    
    def get_name(self) -> str:
        """Return the transformation name"""
        raise NotImplementedError

class DataTransformationRegistry:
    """Registry for all data transformation functions"""
    
    def __init__(self, enabled_transformations: Optional[List[str]] = None):
        """
        Initialize registry with specified transformations
        
        Args:
            enabled_transformations: List of transformation names to enable. 
                                   If None, enables all transformations.
        """
        self.transformations = {}
        self._load_transformations(enabled_transformations)
    
    def _load_transformations(self, enabled_transformations: Optional[List[str]] = None) -> None:
        """Load specified transformations into registry"""
        all_transformations = {
            # Basic Data Transformers
            "csv_to_list": lambda x: x.split('\n') if isinstance(x, str) else x,
            "dict_to_list": lambda x: [x] if isinstance(x, dict) else x,
            "ensure_list": lambda x: x if isinstance(x, list) else [x],
            "flatten_list": self._flatten_list,
            "deduplicate_list": self._deduplicate_list,
            "sort_list": self._sort_list,
            "limit_list": self._limit_list,
            "filter_empty": self._filter_empty,
            "filter_none": self._filter_none,
            "trim_strings": self._trim_strings,
            "lowercase_strings": self._lowercase_strings,
            "uppercase_strings": self._uppercase_strings,
            
            # Data Extractors
            "extract_field": self._extract_field,
            "extract_keys": self._extract_keys,
            "extract_values": self._extract_values,
            "extract_nested": self._extract_nested,
            "extract_first": self._extract_first,
            "extract_last": self._extract_last,
            
            # Data Converters
            "to_string": self._to_string,
            "to_list": self._to_list,
            "to_dict": self._to_dict,
            "to_boolean": self._to_boolean,
            "to_integer": self._to_integer,
            "to_float": self._to_float,
            
            # Data Validators
            "validate_required_fields": self._validate_required_fields,
            "validate_data_structure": self._validate_data_structure,
            "provide_defaults": self._provide_defaults,
            "validate_list": self._validate_list,
            "validate_dict": self._validate_dict,
            "validate_string": self._validate_string,
            "validate_boolean": self._validate_boolean,
            "validate_integer": self._validate_integer,
            "validate_float": self._validate_float,
            
            # Format Transformers
            "transform_clusters_to_flat": self._transform_clusters_to_flat,
            "validate_rss_input_format": self._validate_rss_input_format,
            "clean_rss_entries": self._clean_rss_entries,
            "validate_rss_entries": self._validate_rss_entries,
            "rename_key": self._rename_key,
            "filter_current_cluster": self._filter_current_cluster,
            "filter_by_cluster": self._filter_by_cluster,
            "prepare_cluster_queue": self._prepare_cluster_queue,
            "get_current_cluster_name": self._get_current_cluster_name,
            "validate_cluster_index": self._validate_cluster_index,
            "break_clusters": self._break_clusters,
            "iterate_collection": self._iterate_collection,
        }
        
        if enabled_transformations is None:
            # Enable all transformations
            transformations_to_load = all_transformations
        else:
            # Enable only specified transformations
            transformations_to_load = {name: func for name, func in all_transformations.items() 
                                     if name in enabled_transformations}
        
        self.transformations = transformations_to_load
    
    def get_transformation(self, name: str) -> Optional[Callable]:
        """Get transformation function by name"""
        return self.transformations.get(name)
    
    def get_available_transformations(self) -> List[str]:
        """Get list of all available transformation names"""
        return list(self.transformations.keys())
    
    def is_available(self, name: str) -> bool:
        """Check if transformation is available"""
        return name in self.transformations
    
    # Data Transformers
    def _flatten_list(self, value: Any) -> Any:
        """Flatten nested lists"""
        if not isinstance(value, list):
            return value
        flattened = []
        for item in value:
            if isinstance(item, list):
                flattened.extend(self._flatten_list(item))
            else:
                flattened.append(item)
        return flattened
    
    def _deduplicate_list(self, value: Any) -> Any:
        """Remove duplicates from list"""
        if not isinstance(value, list):
            return value
        return list(dict.fromkeys(value))  # Preserves order
    
    def _sort_list(self, value: Any) -> Any:
        """Sort list items"""
        if not isinstance(value, list):
            return value
        return sorted(value)
    
    def _limit_list(self, value: Any, limit: int = 10) -> Any:
        """Limit list to N items"""
        if not isinstance(value, list):
            return value
        return value[:limit]
    
    def _filter_empty(self, value: Any) -> Any:
        """Remove empty values from list"""
        if not isinstance(value, list):
            return value
        return [item for item in value if item not in ('', None, [], {})]
    
    def _filter_none(self, value: Any) -> Any:
        """Remove None values from list"""
        if not isinstance(value, list):
            return value
        return [item for item in value if item is not None]
    
    def _trim_strings(self, value: Any) -> Any:
        """Trim whitespace from strings in list"""
        if not isinstance(value, list):
            return value
        return [item.strip() if isinstance(item, str) else item for item in value]
    
    def _lowercase_strings(self, value: Any) -> Any:
        """Convert strings to lowercase in list"""
        if not isinstance(value, list):
            return value
        return [item.lower() if isinstance(item, str) else item for item in value]
    
    def _uppercase_strings(self, value: Any) -> Any:
        """Convert strings to uppercase in list"""
        if not isinstance(value, list):
            return value
        return [item.upper() if isinstance(item, str) else item for item in value]
    
    # Data Extractors
    def _extract_field(self, value: Any, field: str) -> Any:
        """Extract specific field from list of dicts"""
        if not isinstance(value, list):
            return value
        return [item[field] for item in value if isinstance(item, dict) and field in item]
    
    def _extract_keys(self, value: Any, keys: Optional[List[str]] = None) -> Any:
        """Extract specific keys from dict"""
        if not isinstance(value, dict):
            return value
        if keys is None:
            return list(value.keys())
        return {k: v for k, v in value.items() if k in keys}
    
    def _extract_values(self, value: Any) -> Any:
        """Extract values from dict"""
        if not isinstance(value, dict):
            return value
        return list(value.values())
    
    def _extract_nested(self, value: Any, path: str) -> Any:
        """Extract nested field from dict using dot notation"""
        if not isinstance(value, dict):
            return value
        keys = path.split('.')
        current = value
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return None
        return current
    
    def _extract_first(self, value: Any) -> Any:
        """Extract first item from list"""
        if not isinstance(value, list) or not value:
            return value
        return value[0]
    
    def _extract_last(self, value: Any) -> Any:
        """Extract last item from list"""
        if not isinstance(value, list) or not value:
            return value
        return value[-1]
    
    # Data Converters
    def _to_string(self, value: Any) -> Any:
        """Convert value to string"""
        return str(value) if value is not None else None
    
    def _to_list(self, value: Any) -> Any:
        """Convert value to list"""
        if isinstance(value, list):
            return value
        elif isinstance(value, dict):
            return [value]
        elif value is not None:
            return [value]
        return []
    
    def _to_dict(self, value: Any) -> Any:
        """Convert value to dict"""
        if isinstance(value, dict):
            return value
        elif value is not None:
            return {"value": value}
        return {}
    
    def _to_boolean(self, value: Any) -> Any:
        """Convert value to boolean"""
        if isinstance(value, bool):
            return value
        elif isinstance(value, str):
            return value.lower() in ('true', '1', 'yes', 'on')
        elif isinstance(value, (int, float)):
            return bool(value)
        return False
    
    def _to_integer(self, value: Any) -> Any:
        """Convert value to integer"""
        if isinstance(value, int):
            return value
        elif isinstance(value, (str, float)):
            try:
                return int(value)
            except:
                return None
        return None
    
    def _to_float(self, value: Any) -> Any:
        """Convert value to float"""
        if isinstance(value, float):
            return value
        elif isinstance(value, (str, int)):
            try:
                return float(value)
            except:
                return None
        return None
    
    # Data Validators
    def _validate_required_fields(self, value: Any, required_fields: Optional[List[str]] = None) -> Any:
        """Validate that required fields exist in dict"""
        if not isinstance(value, dict):
            return value
        if required_fields is None:
            return value
        missing_fields = [field for field in required_fields if field not in value]
        if missing_fields:
            raise ValueError(f"Missing required fields: {missing_fields}")
        return value
    
    def _validate_data_structure(self, value: Any, expected_structure: Optional[Dict[str, type]] = None) -> Any:
        """Validate data structure matches expected format"""
        if not isinstance(value, dict):
            return value
        if expected_structure is None:
            return value
        for key, expected_type in expected_structure.items():
            if key in value:
                if not isinstance(value[key], expected_type):
                    raise ValueError(f"Field '{key}' should be {expected_type}, got {type(value[key])}")
        return value
    
    def _provide_defaults(self, value: Any, defaults: Optional[Dict[str, Any]] = None) -> Any:
        """Provide default values for missing fields"""
        if not isinstance(value, dict):
            return value
        if defaults is None:
            return value
        result = value.copy()
        for key, default_value in defaults.items():
            if key not in result:
                result[key] = default_value
        return result
    
    def _validate_list(self, value: Any) -> Any:
        """Ensure value is a list"""
        return value if isinstance(value, list) else None
    
    def _validate_dict(self, value: Any) -> Any:
        """Ensure value is a dictionary"""
        return value if isinstance(value, dict) else None
    
    def _validate_string(self, value: Any, context: Optional[dict] = None) -> Any:
        """Ensure value is a string"""
        return value if isinstance(value, str) else None
    
    def _validate_boolean(self, value: Any) -> Any:
        """Ensure value is boolean"""
        return value if isinstance(value, bool) else None
    
    def _validate_integer(self, value: Any) -> Any:
        """Ensure value is integer"""
        return value if isinstance(value, int) else None
    
    def _validate_float(self, value: Any) -> Any:
        """Ensure value is float"""
        return value if isinstance(value, float) else None
    
    # Format Transformers
    def _transform_clusters_to_flat(self, value: Any) -> Any:
        """Transform clusters format to flat format"""
        if not isinstance(value, dict):
            return value
        
        # If it's already in the expected format, return as is
        if "feed_url" in value and "keywords" in value:
            return value
        
        # If it's in clusters format, transform it
        if "clusters" in value:
            clusters = value["clusters"]
            if clusters:
                first_cluster_name = list(clusters.keys())[0]
                keywords = clusters[first_cluster_name]
                transformed = {
                    "feed_url": "",  # Will be set by caller or config
                    "keywords": keywords
                }
                return transformed
        
        return value
    
    def _validate_rss_input_format(self, value: Any) -> Any:
        """Validate RSS input has correct format"""
        if not isinstance(value, dict):
            raise ValueError("RSS input must be a dictionary")
        
        # Check for required fields
        required_fields = ["feed_url", "keywords"]
        missing_fields = [field for field in required_fields if field not in value]
        if missing_fields:
            raise ValueError(f"RSS input missing required fields: {missing_fields}")
        
        # Validate field types
        if not isinstance(value["feed_url"], str):
            raise ValueError("feed_url must be a string")
        if not isinstance(value["keywords"], list):
            raise ValueError("keywords must be a list")
        
        return value
    
    def _clean_rss_entries(self, value: Any) -> Any:
        """Clean raw RSS entries from feedparser"""
        if not isinstance(value, list):
            return value
        
        cleaned_entries = []
        for entry in value:
            # Extract only the fields RSSParserAgent needs
            # Handle both feedparser format and our RSS parser format
            cleaned_entry = {
                "title": entry.get("title", ""),
                "link": entry.get("link", ""),
                "summary": entry.get("summary") or entry.get("description", ""),
                "published": entry.get("published") or entry.get("pubDate") or entry.get("date", ""),
                "author": entry.get("author", ""),
                "categories": entry.get("categories", []),
                "feed_name": entry.get("feed_name", ""),
                "fetched_at": entry.get("fetched_at", "")
            }
            # Remove all the messy feedparser fields like meta, rss:@, enclosures, etc.
            cleaned_entries.append(cleaned_entry)
        
        return cleaned_entries
    
    def _validate_rss_entries(self, value: Any) -> Any:
        """Validate cleaned RSS entries have required fields"""
        if not isinstance(value, list):
            raise ValueError("RSS entries must be a list")
        
        for i, entry in enumerate(value):
            if not isinstance(entry, dict):
                raise ValueError(f"RSS entry {i} must be a dictionary")
            
            # Check for required fields
            required_fields = ["title", "link"]
            missing_fields = [field for field in required_fields if not entry.get(field)]
            if missing_fields:
                raise ValueError(f"RSS entry {i} missing required fields: {missing_fields}")
            
            # Ensure summary exists (can be empty string)
            if "summary" not in entry:
                entry["summary"] = ""
        
        return value
    
    def _rename_key(self, value: Any, old_key: str, new_key: str) -> Any:
        """Rename a key in a dictionary"""
        if not isinstance(value, dict):
            return value
        if old_key in value:
            result = value.copy()
            result[new_key] = result.pop(old_key)
            return result
        return value
    
    def _filter_current_cluster(self, value: Any, context: Optional[dict] = None) -> Any:
        """Filter search_clusters to only include the current cluster"""
        if not isinstance(value, dict) or "clusters" not in value:
            return value
        
        if context is None or "current_cluster_name" not in context:
            return value
        
        current_cluster_name = context["current_cluster_name"]
        clusters = value.get("clusters", {})
        
        if current_cluster_name not in clusters:
            return value
        
        # Return a new dict with only the current cluster
        return {
            "clusters": {
                current_cluster_name: clusters[current_cluster_name]
            }
        }
    
    def _filter_by_cluster(self, value: Any, context: Optional[dict] = None) -> Any:
        """Filter tagged articles by cluster name"""
        if not isinstance(value, list):
            return []
        
        if context is None:
            return value
        
        # Get cluster field name and target cluster from context
        cluster_field = context.get("cluster_field", "cluster_tags")
        target_cluster = context.get("target_cluster")
        
       
        
        filtered_articles = []
        for article in value:
            if not isinstance(article, dict):
                continue
            
            # Check if article has cluster_tags field
            cluster_tags = article.get(cluster_field, [])
            
            # If cluster_tags is a list, check if target_cluster is in it
            if isinstance(cluster_tags, list) and target_cluster in cluster_tags:
                filtered_articles.append(article)
            # If cluster_tags is a string, check for exact match
            elif isinstance(cluster_tags, str) and cluster_tags == target_cluster:
                filtered_articles.append(article)
        
    def _prepare_cluster_queue(self, value: Any, context: Optional[dict] = None) -> Any:
        """Prepare cluster queue from search_clusters"""
        if not isinstance(value, dict) or "clusters" not in value:
            return {"cluster_queue": [], "total_clusters": 0}
        
        clusters = value.get("clusters", {})
        cluster_names = list(clusters.keys())
        
        return {
            "cluster_queue": cluster_names,
            "total_clusters": len(cluster_names)
        }
    
    def _get_current_cluster_name(self, value: Any, context: Optional[dict] = None) -> Any:
        """Get current cluster name from cluster queue and index"""
        if not isinstance(value, list):
            return None
        
        if context is None or "current_index" not in context:
            return None
        
        current_index = context["current_index"]
        if current_index >= len(value):
            return None
        
        return value[current_index]
    
    def _validate_cluster_index(self, value: Any, context: Optional[dict] = None) -> Any:
        """Validate that current index is within bounds of cluster queue"""
        if not isinstance(value, list):
            return False
        
        if context is None or "current_index" not in context:
            return False
        
        current_index = context["current_index"]
        return 0 <= current_index < len(value)
    
    def _break_clusters(self, value: Any) -> Any:
        """Break nested clusters structure into flat list of cluster names and count"""
        if not isinstance(value, dict) or "clusters" not in value:
            return {
                "cluster_names": [],
                "total_clusters": 0
            }
        
        clusters = value.get("clusters", {})
        cluster_names = list(clusters.keys())
        total_clusters = len(cluster_names)
        
        return {
            "cluster_names": cluster_names,
            "total_clusters": total_clusters
        }
    
    def _iterate_collection(self, value: Any, context: Optional[dict] = None) -> Any:
        """Iterate over a collection using provided context."""
        if context is None:
            return {
                "current_item": None,
                "current_terms": [],
                "has_next": False,
                "next_action": "should_exit",
                "current_index": 0,
                "total_items": 0
            }
        
        item_key = context.get("item_key", "clusters")
        index_field = context.get("index_field", "current_index")
        output_name = context.get("output_name", "current_item")
        output_terms = context.get("output_terms", "current_terms")

        # Defensive fallback
        if not value or item_key not in value:
            return {
                output_name: None,
                output_terms: [],
                "has_next": False,
                "next_action": "should_exit",
                index_field: 0,
                "total_items": 0
            }

        item_dict = value[item_key]
        item_names = list(item_dict.keys())
        current_index = context.get(index_field, 0)

        has_next = current_index < len(item_names)
        if has_next:
            current_name = item_names[current_index]
            current_terms = item_dict[current_name]
            next_index = current_index + 1
            has_next = next_index < len(item_names)
            next_action = "should_loop" if has_next else "should_exit"

            return {
                output_name: current_name,
                output_terms: current_terms,
                index_field: next_index,
                "has_next": has_next,
                "next_action": next_action,
                "total_items": len(item_names)
            }
        else:
            return {
                output_name: None,
                output_terms: [],
                "has_next": False,
                "next_action": "should_exit",
                index_field: current_index,
                "total_items": len(item_names)
            } 