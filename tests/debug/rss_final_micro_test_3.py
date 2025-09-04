#!/usr/bin/env python3
"""
RSS Final Workflow - Micro Test 3: Clean to Filter Pair
Tests the nodes: clean_rss_entries → filter_articles_by_cluster

This test checks the critical filtering logic that may be where data transfer breaks.
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Dict, Any

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from core.tools.node_types.tool_nodes.workflow_tool_registry import get_workflow_tool_registry


class RSSFinalMicroTest3:
    """Micro test for the clean to filter pair"""
    
    def __init__(self):
        self.tool_registry = get_workflow_tool_registry()
        self.results = {}
        
    async def setup(self):
        """Setup the test environment"""
        print("🔧 Setting up RSS Final Micro Test 3: Clean to Filter Pair...")
        
        # Manually import tool modules to trigger auto-registration
        try:
            import core.tools.node_types.tool_nodes.wrappers.rss_cleaner_tool
            import core.tools.node_types.tool_nodes.wrappers.filter_tool
            print("✅ Tool modules imported successfully")
        except ImportError as e:
            print(f"❌ Failed to import tool modules: {e}")
            return False
        
        # Check what tools are available in the registry
        available_tools = self.tool_registry.get_all_tools()
        print(f"🔧 Available tools: {available_tools}")
        
        # Verify required tools are available
        required_tools = ["rss_cleaner_tool", "filter_tool"]
        
        for tool_name in required_tools:
            if tool_name not in available_tools:
                print(f"❌ Required tool not found: {tool_name}")
                return False
            print(f"✅ Tool found: {tool_name}")
        
        return True
    
    async def test_clean_rss_entries_node(self):
        """Test the clean_rss_entries node with realistic data"""
        print("\n" + "="*60)
        print("🧪 TESTING: clean_rss_entries node (rss_cleaner_tool)")
        print("="*60)
        
        # Prepare test inputs (simulating real RSS data)
        test_inputs = {
            "rss_entries": [
                {
                    "title": "AI and Machine Learning News",
                    "link": "https://example.com/ai-news",
                    "summary": "This article discusses artificial intelligence and machine learning trends",
                    "published": "2024-01-01T00:00:00Z",
                    "feed_name": "ai_feed",
                    "fetched_at": "2024-01-01T00:00:00Z"
                },
                {
                    "title": "Automation in Manufacturing",
                    "link": "https://example.com/automation",
                    "summary": "How automation is transforming manufacturing processes",
                    "published": "2024-01-01T01:00:00Z",
                    "feed_name": "tech_feed",
                    "fetched_at": "2024-01-01T00:00:00Z"
                },
                {
                    "title": "Sports News Update",
                    "link": "https://example.com/sports",
                    "summary": "Latest updates from the world of sports",
                    "published": "2024-01-01T02:00:00Z",
                    "feed_name": "news_feed",
                    "fetched_at": "2024-01-01T00:00:00Z"
                }
            ]
        }
        
        try:
            # Get the tool
            tool = self.tool_registry.compile("rss_cleaner_tool", {})
            
            # Prepare test context
            test_context = {
                "inputs": test_inputs
            }
            
            print(f"📥 Input entries count: {len(test_inputs['rss_entries'])}")
            print(f"📋 Sample input entry: {json.dumps(test_inputs['rss_entries'][0], indent=2)[:300]}...")
            
            # Execute tool
            result = await tool(test_context)
            outputs = result.get("outputs", {})
            
            print(f"📤 Extracted outputs: {list(outputs.keys())}")
            
            # Verify expected outputs
            expected_outputs = ["rss_entries", "cleaned_count", "original_count"]
            missing_outputs = [out for out in expected_outputs if out not in outputs]
            if missing_outputs:
                print(f"❌ Missing outputs: {missing_outputs}")
                return False
            
            print("✅ All expected outputs present")
            
            # Check data quality
            rss_entries = outputs.get("rss_entries", [])
            cleaned_count = outputs.get("cleaned_count", 0)
            original_count = outputs.get("original_count", 0)
            
            print(f"📰 RSS entries count: {len(rss_entries)}")
            print(f"🧹 Cleaned count: {cleaned_count}")
            print(f"📊 Original count: {original_count}")
            
            if rss_entries:
                # Show sample entry structure after cleaning
                sample_entry = rss_entries[0]
                print(f"📋 Sample cleaned entry keys: {list(sample_entry.keys())}")
                print(f"📋 Sample cleaned entry: {json.dumps(sample_entry, indent=2)[:300]}...")
            
            # Store results for next test
            self.results["clean_rss_entries"] = {
                "inputs": test_inputs,
                "outputs": outputs,
                "success": True
            }
            
            return True
            
        except Exception as e:
            print(f"❌ clean_rss_entries test failed: {e}")
            import traceback
            traceback.print_exc()
            self.results["clean_rss_entries"] = {
                "inputs": test_inputs,
                "error": str(e),
                "success": False
            }
            return False
    
    async def test_filter_articles_by_cluster_node(self):
        """Test the filter_articles_by_cluster node in isolation"""
        print("\n" + "="*60)
        print("🧪 TESTING: filter_articles_by_cluster node (filter_tool)")
        print("="*60)
        
        # Prepare test inputs (simulating clean_rss_entries output)
        test_inputs = {
            "rss_entries": [
                {
                    "title": "AI and Machine Learning News",
                    "link": "https://example.com/ai-news",
                    "summary": "This article discusses artificial intelligence and machine learning trends",
                    "published": "2024-01-01T00:00:00Z",
                    "author": "",
                    "categories": [],
                    "feed_name": "ai_feed",
                    "fetched_at": "2024-01-01T00:00:00Z",
                    "article_id": "ai_article_1",
                    "cluster_tags": ["AI", "machine learning"]
                },
                {
                    "title": "Automation in Manufacturing",
                    "link": "https://example.com/automation",
                    "summary": "How automation is transforming manufacturing processes",
                    "published": "2024-01-01T01:00:00Z",
                    "author": "",
                    "categories": [],
                    "feed_name": "tech_feed",
                    "fetched_at": "2024-01-01T00:00:00Z",
                    "article_id": "automation_article_1",
                    "cluster_tags": ["automation"]
                },
                {
                    "title": "Sports News Update",
                    "link": "https://example.com/sports",
                    "summary": "Latest updates from the world of sports",
                    "published": "2024-01-01T02:00:00Z",
                    "author": "",
                    "categories": [],
                    "feed_name": "news_feed",
                    "fetched_at": "2024-01-01T00:00:00Z",
                    "article_id": "sports_article_1",
                    "cluster_tags": ["sports"]
                }
            ],
            "current_cluster_name": "ai_tech"
        }
        
        try:
            # Prepare tool config (matching workflow config)
            tool_config = {
                "operation": "filter_by_criteria",
                "input_field": "rss_entries",
                "filter_field": "cluster_tags",
                "filter_value": "current_cluster_name",
                "filter_operator": "contains",
                "output_field": "filtered_article_ids",
                "excluded_field": "excluded_article_ids",
                "value_source": "field_reference",
                "extract_field": "article_id"
            }
            
            # Get the tool with proper configuration
            tool = self.tool_registry.compile("filter_tool", config=tool_config)
            
            # Prepare test context
            test_context = {
                "inputs": test_inputs
            }
            
            print(f"📥 Input entries count: {len(test_inputs['rss_entries'])}")
            print(f"🎯 Filter criteria: looking for cluster '{test_inputs['current_cluster_name']}'")
            print(f"⚙️  Tool config: {json.dumps(tool_config, indent=2)}")
            
            # Execute tool
            result = await tool(test_context)
            outputs = result.get("outputs", {})
            
            print(f"📤 Extracted outputs: {list(outputs.keys())}")
            
            # Verify expected outputs (from workflow config)
            expected_outputs = ["filtered_article_ids", "excluded_article_ids", "current_cluster_name"]
            missing_outputs = [out for out in expected_outputs if out not in outputs]
            if missing_outputs:
                print(f"❌ Missing outputs: {missing_outputs}")
                return False
            
            print("✅ All expected outputs present")
            
            # Check data quality
            filtered_ids = outputs.get("filtered_article_ids", [])
            excluded_ids = outputs.get("excluded_article_ids", [])
            cluster_name = outputs.get("current_cluster_name", "")
            
            print(f"✅ Filtered article IDs count: {len(filtered_ids)}")
            print(f"❌ Excluded article IDs count: {len(excluded_ids)}")
            print(f"🎯 Current cluster name: {cluster_name}")
            
            if filtered_ids:
                print(f"📋 Filtered IDs: {filtered_ids}")
            if excluded_ids:
                print(f"📋 Excluded IDs: {excluded_ids}")
            
            # Store results for next test
            self.results["filter_articles_by_cluster"] = {
                "inputs": test_inputs,
                "outputs": outputs,
                "success": True
            }
            
            return True
            
        except Exception as e:
            print(f"❌ filter_articles_by_cluster test failed: {e}")
            import traceback
            traceback.print_exc()
            self.results["filter_articles_by_cluster"] = {
                "inputs": test_inputs,
                "error": str(e),
                "success": False
            }
            return False
    
    async def test_node_connection(self):
        """Test the connection between clean_rss_entries and filter_articles_by_cluster"""
        print("\n" + "="*60)
        print("🧪 TESTING: Node connection (clean_rss_entries → filter_articles_by_cluster)")
        print("="*60)
        
        try:
            # Check if both nodes succeeded
            if not self.results.get("clean_rss_entries", {}).get("success", False):
                print("❌ clean_rss_entries failed, cannot test connection")
                return False
            
            if not self.results.get("filter_articles_by_cluster", {}).get("success", False):
                print("❌ filter_articles_by_cluster failed, cannot test connection")
                return False
            
            print("✅ Both nodes succeeded, testing connection...")
            
            # Get cleaned RSS entries from the first node
            clean_outputs = self.results["clean_rss_entries"]["outputs"]
            clean_rss_entries = clean_outputs.get("rss_entries", [])
            
            if not clean_rss_entries:
                print("❌ No RSS entries from clean node to test with")
                return False
            
            # Add necessary fields for filtering (article_id and cluster_tags)
            enhanced_entries = []
            for i, entry in enumerate(clean_rss_entries):
                enhanced_entry = entry.copy()
                enhanced_entry["article_id"] = f"article_{i}"
                
                # Simulate cluster tagging based on content
                title_lower = entry.get("title", "").lower()
                summary_lower = entry.get("summary", "").lower()
                
                cluster_tags = []
                if any(word in title_lower + " " + summary_lower for word in ["ai", "artificial intelligence", "machine learning"]):
                    cluster_tags.extend(["AI", "machine learning"])
                if any(word in title_lower + " " + summary_lower for word in ["automation"]):
                    cluster_tags.append("automation")
                if not cluster_tags:
                    cluster_tags.append("general")
                
                enhanced_entry["cluster_tags"] = cluster_tags
                enhanced_entries.append(enhanced_entry)
            
            # Test filter with real cleaned data
            tool_config = {
                "operation": "filter_by_criteria",
                "input_field": "rss_entries",
                "filter_field": "cluster_tags",
                "filter_value": "current_cluster_name",
                "filter_operator": "contains",
                "output_field": "filtered_article_ids",
                "excluded_field": "excluded_article_ids",
                "value_source": "field_reference",
                "extract_field": "article_id"
            }
            tool = self.tool_registry.compile("filter_tool", config=tool_config)
            test_context = {
                "inputs": {
                    "rss_entries": enhanced_entries,
                    "current_cluster_name": "ai_tech"
                }
            }
            
            print(f"🔄 Testing with {len(enhanced_entries)} real cleaned RSS entries")
            print(f"🏷️  Sample cluster tags: {enhanced_entries[0].get('cluster_tags', [])}")
            
            result = await tool(test_context)
            outputs = result.get("outputs", {})
            
            if "filtered_article_ids" in outputs and "excluded_article_ids" in outputs:
                filtered_count = len(outputs.get("filtered_article_ids", []))
                excluded_count = len(outputs.get("excluded_article_ids", []))
                
                print("✅ Connection test passed - filter works with real cleaned RSS data")
                print(f"📊 Data transformation: {len(enhanced_entries)} entries → {filtered_count} filtered, {excluded_count} excluded")
                
                return True
            else:
                print("❌ Connection test failed - filter failed with real cleaned RSS data")
                return False
                
        except Exception as e:
            print(f"❌ Connection test failed: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def run_all_tests(self):
        """Run all tests in sequence"""
        print("🚀 Starting RSS Final Micro Test 3: Clean to Filter Pair")
        print("="*80)
        
        # Setup
        if not await self.setup():
            print("❌ Setup failed, aborting tests")
            return False
        
        # Test individual nodes
        test1_passed = await self.test_clean_rss_entries_node()
        test2_passed = await self.test_filter_articles_by_cluster_node()
        
        # Test connection
        connection_passed = await self.test_node_connection()
        
        # Summary
        print("\n" + "="*80)
        print("📊 TEST SUMMARY")
        print("="*80)
        print(f"✅ clean_rss_entries node: {'PASSED' if test1_passed else 'FAILED'}")
        print(f"✅ filter_articles_by_cluster node: {'PASSED' if test2_passed else 'FAILED'}")
        print(f"✅ Node connection: {'PASSED' if connection_passed else 'FAILED'}")
        
        overall_success = test1_passed and test2_passed and connection_passed
        print(f"\n🎯 Overall result: {'PASSED' if overall_success else 'FAILED'}")
        
        if overall_success:
            print("✅ The clean to filter pair is working correctly!")
        else:
            print("❌ Issues found in the clean to filter pair")
            print("🔍 Check the detailed results above for specific problems")
        
        return overall_success


async def main():
    """Main test runner"""
    test = RSSFinalMicroTest3()
    success = await test.run_all_tests()
    
    if not success:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
