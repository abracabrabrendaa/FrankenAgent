#!/usr/bin/env python3
"""
Generic Filter Tool - Universal filtering with configurable criteria
"""

from typing import Dict, Any, Optional
from core.frameworks.langgraph.node_types.tool_nodes.task_tools.task_registry import (
    get_workflow_task_registry, ToolCallable
)


def build_filter_tool(config: Dict[str, Any]) -> ToolCallable:
    """Builder function that returns the filter tool callable"""
    
    # Capture per-tool config here
    operation = config.get("operation", "filter_by_criteria")
    
    async def run(ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Filter tool execution"""
        try:
            # Create filter tool instance
            tool = GenericFilterTool(config)
            
            # Extract inputs from context
            inputs = ctx.get("inputs", {})
            
            # Execute the appropriate operation
            if operation == "filter_by_criteria":
                result = await tool.filter_by_criteria(inputs)
            elif operation == "extract_by_ids":
                result = await tool.extract_by_ids(inputs)
            else:
                result = {"status": "error", "message": f"Unknown operation: {operation}"}
            
            return result
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "operation": operation
            }
    
    return run


class GenericFilterTool:
    """Universal filtering tool - if field is X then do Y"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config if config is not None else {}
    
    async def filter_by_criteria(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Generic filtering with configurable criteria"""
        # Extract configuration
        input_field = self.config.get("input_field", "items")
        filter_field = self.config.get("filter_field", "status")
        filter_value = self.config.get("filter_value", "active")
        filter_operator = self.config.get("filter_operator", "equals")
        output_field = self.config.get("output_field", "filtered_items")
        excluded_field = self.config.get("excluded_field", "excluded_items")
        value_source = self.config.get("value_source", "literal")
        extract_field = self.config.get("extract_field")  # New: extract specific field from filtered items
        skip_filter = self.config.get("skip", False)  # New: bypass filtering entirely
        
        # Get input data
        input_list = data.get(input_field, [])
        
        # Resolve filter value (literal or field reference)
        if value_source == "field_reference":
            actual_filter_value = data.get(filter_value)
        else:
            actual_filter_value = filter_value
        
        # Skip filtering if configured
        if skip_filter:
            filtered_items = input_list.copy()
            excluded_items = []
        else:
            # Apply filtering
            filtered_items = []
            excluded_items = []
            
            for i, item in enumerate(input_list):
                if self._matches_criteria(item, filter_field, actual_filter_value, filter_operator):
                    filtered_items.append(item)
                else:
                    excluded_items.append(item)
        
        # Extract specific field if configured
        if extract_field and filtered_items:
            if isinstance(filtered_items[0], dict) and extract_field in filtered_items[0]:
                filtered_items = [item[extract_field] for item in filtered_items]
        
        # Build filter statistics
        filter_stats = {
            "total_input": len(input_list),
            "filtered_count": len(filtered_items),
            "excluded_count": len(excluded_items),
            "filter_criteria": {
                "field": filter_field,
                "value": actual_filter_value,
                "operator": filter_operator
            }
        }
        
        # Build result - only emit declared outputs (no pass-through)
        result = {
            output_field: filtered_items,
            excluded_field: excluded_items,
            "current_cluster_name": data.get("current_cluster_name"),
            "filter_stats": filter_stats
        }
        
        return result
    
    async def extract_by_ids(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract items by their IDs from a list"""
        input_field = self.config.get("input_field", "items")
        id_field = self.config.get("id_field", "id")
        id_list = data.get(self.config.get("id_list", "id_list"), [])
        output_field = self.config.get("output_field", "extracted_items")
        
        # Get input data
        input_list = data.get(input_field, [])
        
        # Special handling for RSS article extraction
        # If we have tagged_articles with article_ids like "article_0001" and filtered_entries,
        # we need to extract from filtered_entries using the index from the article_id
        if input_field == "tagged_articles" and "filtered_entries" in data:
            filtered_entries = data.get("filtered_entries", [])
            
            extracted_items = []
            for article_id in id_list:
                # Extract index from article_id like "article_0001" -> 1
                if isinstance(article_id, str) and article_id.startswith("article_"):
                    try:
                        index = int(article_id.split("_")[1])
                        if 0 <= index < len(filtered_entries):
                            article = filtered_entries[index].copy()
                            # Add the article_id for reference
                            article["article_id"] = article_id
                            extracted_items.append(article)
                    except (ValueError, IndexError):
                        pass
                else:
                    pass
        else:
            # Standard extraction by ID matching
            extracted_items = []
            for item in input_list:
                if item.get(id_field) in id_list:
                    extracted_items.append(item)
        
        # Build result - only emit declared outputs (no pass-through)
        result = {
            output_field: extracted_items,
            "current_cluster_name": data.get("current_cluster_name"),
            "requested_count": len(id_list),
            "retrieved_count": len(extracted_items)
        }
        
        return result
    
    def _matches_criteria(self, item: Dict[str, Any], field: str, value: Any, operator: str) -> bool:
        """Check if item matches the filter criteria"""
        item_value = item.get(field)
        
        if operator == "equals":
            return item_value == value
        elif operator == "not_equals":
            return item_value != value
        elif operator == "contains":
            if isinstance(item_value, str) and isinstance(value, str):
                return value.lower() in item_value.lower()
            elif isinstance(item_value, list):
                return value in item_value
            return False
        elif operator == "not_contains":
            if isinstance(item_value, str) and isinstance(value, str):
                return value.lower() not in item_value.lower()
            elif isinstance(item_value, list):
                return value not in item_value
            return True
        elif operator == "exists":
            return item_value is not None and item_value != ""
        elif operator == "not_exists":
            return item_value is None or item_value == ""
        elif operator == "starts_with":
            if isinstance(item_value, str) and isinstance(value, str):
                return item_value.lower().startswith(value.lower())
            return False
        elif operator == "ends_with":
            if isinstance(item_value, str) and isinstance(value, str):
                return item_value.lower().endswith(value.lower())
            return False
        elif operator == "greater_than":
            try:
                if item_value is None:
                    return False
                return float(item_value) > float(value)
            except (ValueError, TypeError):
                return False
        elif operator == "less_than":
            try:
                if item_value is None:
                    return False
                return float(item_value) < float(value)
            except (ValueError, TypeError):
                return False
        else:
            return False


# Module-level registration (executes on import)
get_workflow_task_registry().register("filter_tool", build_filter_tool)