#!/usr/bin/env python3
"""
RSS Final Workflow - Micro Test 4: Filter to Store Pair
Tests the nodes: filter_articles_by_cluster → store_articles

This test checks the critical data persistence step that may be where data transfer breaks.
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


class RSSFinalMicroTest4:
    """Micro test for the filter to store pair"""
    
    def __init__(self):
        self.tool_registry = get_workflow_tool_registry()
        self.results = {}
        
    async def setup(self):
        """Setup the test environment"""
        print("🔧 Setting up RSS Final Micro Test 4: Filter to Store Pair...")
        
        # Manually import tool modules to trigger auto-registration
        try:
            import core.tools.node_types.tool_nodes.wrappers.filter_tool
            import core.tools.node_types.tool_nodes.wrappers.article_store_tool
            print("✅ Tool modules imported successfully")
        except ImportError as e:
            print(f"❌ Failed to import tool modules: {e}")
            return False
        
        # Check what tools are available in the registry
        available_tools = self.tool_registry.get_all_tools()
        print(f"🔧 Available tools: {available_tools}")
        
        # Verify required tools are available
        required_tools = ["filter_tool", "article_store_tool"]
        
        for tool_name in required_tools:
            if tool_name not in available_tools:
                print(f"❌ Required tool not found: {tool_name}")
                return False
            print(f"✅ Tool found: {tool_name}")
        
        return True
    
    async def test_filter_articles_by_cluster_node(self):
        """Test the filter_articles_by_cluster node with realistic data"""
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
            "current_cluster_name": "AI"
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
            
            # Verify expected outputs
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
    
    async def test_store_articles_node(self):
        """Test the store_articles node in isolation"""
        print("\n" + "="*60)
        print("🧪 TESTING: store_articles node (article_store_tool)")
        print("="*60)
        
        # Prepare test inputs (simulating filter_articles_by_cluster output)
        test_inputs = {
            "articles": [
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
                }
            ]
        }
        
        try:
            # Get the tool
            tool = self.tool_registry.compile("article_store_tool", {})
            
            # Prepare test context
            test_context = {
                "inputs": test_inputs
            }
            
            print(f"📥 Input articles count: {len(test_inputs['articles'])}")
            print(f"📋 Sample article: {json.dumps(test_inputs['articles'][0], indent=2)[:300]}...")
            
            # Execute tool
            result = await tool(test_context)
            outputs = result.get("outputs", {})
            
            print(f"📤 Extracted outputs: {list(outputs.keys())}")
            
            # Verify expected outputs (from workflow config)
            expected_outputs = ["article_ids", "total_stored", "store_stats"]
            missing_outputs = [out for out in expected_outputs if out not in outputs]
            if missing_outputs:
                print(f"❌ Missing outputs: {missing_outputs}")
                return False
            
            print("✅ All expected outputs present")
            
            # Check data quality
            article_ids = outputs.get("article_ids", [])
            total_stored = outputs.get("total_stored", 0)
            store_stats = outputs.get("store_stats", {})
            
            print(f"💾 Stored article IDs count: {len(article_ids)}")
            print(f"📊 Total stored: {total_stored}")
            print(f"📈 Store stats: {store_stats}")
            
            if article_ids:
                print(f"📋 Stored IDs: {article_ids}")
            
            # Store results for next test
            self.results["store_articles"] = {
                "inputs": test_inputs,
                "outputs": outputs,
                "success": True
            }
            
            return True
            
        except Exception as e:
            print(f"❌ store_articles test failed: {e}")
            import traceback
            traceback.print_exc()
            self.results["store_articles"] = {
                "inputs": test_inputs,
                "error": str(e),
                "success": False
            }
            return False
    
    async def test_node_connection(self):
        """Test the connection between filter_articles_by_cluster and store_articles"""
        print("\n" + "="*60)
        print("🧪 TESTING: Node connection (filter_articles_by_cluster → store_articles)")
        print("="*60)
        
        try:
            # Check if both nodes succeeded
            if not self.results.get("filter_articles_by_cluster", {}).get("success", False):
                print("❌ filter_articles_by_cluster failed, cannot test connection")
                return False
            
            if not self.results.get("store_articles", {}).get("success", False):
                print("❌ store_articles failed, cannot test connection")
                return False
            
            print("✅ Both nodes succeeded, testing connection...")
            
            # Get filtered article IDs from the first node
            filter_outputs = self.results["filter_articles_by_cluster"]["outputs"]
            filtered_ids = filter_outputs.get("filtered_article_ids", [])
            
            if not filtered_ids:
                print("❌ No filtered article IDs from filter node to test with")
                return False
            
            # Get the original RSS entries to create articles for storage
            rss_entries = filter_outputs.get("rss_entries", [])
            current_cluster_name = filter_outputs.get("current_cluster_name", "")
            
            # Create articles from filtered IDs
            articles_to_store = []
            for article_id in filtered_ids:
                # Find the corresponding RSS entry
                matching_entry = next((entry for entry in rss_entries if entry.get("article_id") == article_id), None)
                if matching_entry:
                    articles_to_store.append(matching_entry)
            
            if not articles_to_store:
                print("❌ No articles found to store from filtered IDs")
                return False
            
            # Test store with real filtered data
            tool = self.tool_registry.compile("article_store_tool", {})
            test_context = {
                "inputs": {
                    "articles": articles_to_store
                }
            }
            
            print(f"🔄 Testing with {len(articles_to_store)} filtered articles")
            print(f"🏷️  Sample article: {articles_to_store[0].get('title', 'No title')}")
            
            result = await tool(test_context)
            outputs = result.get("outputs", {})
            
            if "article_ids" in outputs and "total_stored" in outputs:
                stored_count = len(outputs.get("article_ids", []))
                total_stored = outputs.get("total_stored", 0)
                
                print("✅ Connection test passed - store works with real filtered article data")
                print(f"📊 Data transformation: {len(articles_to_store)} articles → {stored_count} stored IDs, total: {total_stored}")
                
                return True
            else:
                print("❌ Connection test failed - store failed with real filtered article data")
                return False
                
        except Exception as e:
            print(f"❌ Connection test failed: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def run_all_tests(self):
        """Run all tests in sequence"""
        print("🚀 Starting RSS Final Micro Test 4: Filter to Store Pair")
        print("="*80)
        
        # Setup
        if not await self.setup():
            print("❌ Setup failed, aborting tests")
            return False
        
        # Test individual nodes
        test1_passed = await self.test_filter_articles_by_cluster_node()
        test2_passed = await self.test_store_articles_node()
        
        # Test connection
        connection_passed = await self.test_node_connection()
        
        # Summary
        print("\n" + "="*80)
        print("📊 TEST SUMMARY")
        print("="*80)
        print(f"✅ filter_articles_by_cluster node: {'PASSED' if test1_passed else 'FAILED'}")
        print(f"✅ store_articles node: {'PASSED' if test2_passed else 'FAILED'}")
        print(f"✅ Node connection: {'PASSED' if connection_passed else 'FAILED'}")
        
        overall_success = test1_passed and test2_passed and connection_passed
        print(f"\n🎯 Overall result: {'PASSED' if overall_success else 'FAILED'}")
        
        if overall_success:
            print("✅ The filter to store pair is working correctly!")
        else:
            print("❌ Issues found in the filter to store pair")
            print("🔍 Check the detailed results above for specific problems")
        
        return overall_success


async def main():
    """Main test runner"""
    test = RSSFinalMicroTest4()
    success = await test.run_all_tests()
    
    if not success:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
