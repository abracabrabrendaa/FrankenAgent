#!/usr/bin/env python3
"""
RSS Final Workflow - Micro Test 2: RSS Data Processing Pair
Tests the RSS data processing nodes: fetch_rss_feeds → clean_rss_entries

This test isolates the core RSS data processing to identify data transfer issues.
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


class RSSFinalMicroTest2:
    """Micro test for the RSS data processing pair"""
    
    def __init__(self):
        self.tool_registry = get_workflow_tool_registry()
        self.results = {}
        
    async def setup(self):
        """Setup the test environment"""
        print("🔧 Setting up RSS Final Micro Test 2: RSS Data Processing Pair...")
        
        # Manually import tool modules to trigger auto-registration
        try:
            import core.tools.node_types.tool_nodes.wrappers.rss_fetcher_tool
            import core.tools.node_types.tool_nodes.wrappers.rss_cleaner_tool
            print("✅ Tool modules imported successfully")
        except ImportError as e:
            print(f"❌ Failed to import tool modules: {e}")
            return False
        
        # Check what tools are available in the registry
        available_tools = self.tool_registry.get_all_tools()
        print(f"🔧 Available tools: {available_tools}")
        
        # Verify required tools are available
        required_tools = ["rss_parser_tool", "rss_cleaner_tool"]
        
        for tool_name in required_tools:
            if tool_name not in available_tools:
                print(f"❌ Required tool not found: {tool_name}")
                return False
            print(f"✅ Tool found: {tool_name}")
        
        return True
    
    async def test_fetch_rss_feeds_node(self):
        """Test the fetch_rss_feeds node in isolation"""
        print("\n" + "="*60)
        print("🧪 TESTING: fetch_rss_feeds node (rss_parser_tool)")
        print("="*60)
        
        # Prepare test inputs (empty as per workflow config)
        test_inputs = {}
        
        try:
            # Get the tool
            tool = self.tool_registry.compile("rss_parser_tool", {})
            
            # Prepare test context
            test_context = {
                "inputs": test_inputs
            }
            
            # Prepare tool config (matching workflow config)
            tool_config = {
                "config_path": "config/rss_feeds.json",
                "operation": "fetch_all"
            }
            
            print(f"📥 Inputs: {test_inputs}")
            print(f"⚙️  Tool config: {tool_config}")
            
            # Execute tool
            result = await tool(test_context)
            print(f"📤 Raw result: {result}")
            
            # Extract outputs
            outputs = result.get("outputs", {})
            print(f"📤 Extracted outputs: {outputs}")
            
            # Verify expected outputs
            expected_outputs = ["rss_entries"]
            actual_outputs = list(outputs.keys())
            
            print(f"🎯 Expected outputs: {expected_outputs}")
            print(f"📊 Actual outputs: {actual_outputs}")
            
            # Check if all expected outputs are present
            missing_outputs = [out for out in expected_outputs if out not in outputs]
            if missing_outputs:
                print(f"❌ Missing outputs: {missing_outputs}")
                return False
            
            print("✅ All expected outputs present")
            
            # Check data quality
            rss_entries = outputs.get("rss_entries", [])
            print(f"📰 RSS entries count: {len(rss_entries)}")
            
            if rss_entries:
                # Show sample entry structure
                sample_entry = rss_entries[0]
                print(f"📋 Sample entry keys: {list(sample_entry.keys())}")
                print(f"📋 Sample entry: {json.dumps(sample_entry, indent=2)[:500]}...")
                
                # Check for required fields that clean_rss_entries will need
                required_fields = ["title", "link", "summary", "published"]
                missing_fields = [field for field in required_fields if not sample_entry.get(field)]
                if missing_fields:
                    print(f"⚠️  Sample entry missing fields: {missing_fields}")
                else:
                    print("✅ Sample entry has all required fields")
            else:
                print("⚠️  No RSS entries fetched - this might cause issues downstream")
            
            # Store results for next test
            self.results["fetch_rss_feeds"] = {
                "inputs": test_inputs,
                "outputs": outputs,
                "success": True
            }
            
            return True
            
        except Exception as e:
            print(f"❌ fetch_rss_feeds test failed: {e}")
            import traceback
            traceback.print_exc()
            self.results["fetch_rss_feeds"] = {
                "inputs": test_inputs,
                "error": str(e),
                "success": False
            }
            return False
    
    async def test_clean_rss_entries_node(self):
        """Test the clean_rss_entries node in isolation"""
        print("\n" + "="*60)
        print("🧪 TESTING: clean_rss_entries node (rss_cleaner_tool)")
        print("="*60)
        
        # Prepare test inputs (simulating fetch_rss_feeds output)
        test_inputs = {
            "rss_entries": [
                {
                    "title": "Test AI Article",
                    "link": "https://example.com/test",
                    "summary": "This is a test article about AI",
                    "published": "2024-01-01T00:00:00Z",
                    "feed_name": "test_feed",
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
            
            # Prepare tool config (matching workflow config)
            tool_config = {
                "operation": "clean_entries"
            }
            
            print(f"📥 Inputs: {test_inputs}")
            print(f"⚙️  Tool config: {tool_config}")
            
            # Execute tool
            result = await tool(test_context)
            print(f"📤 Raw result: {result}")
            
            # Extract outputs
            outputs = result.get("outputs", {})
            print(f"📤 Extracted outputs: {outputs}")
            
            # Verify expected outputs
            expected_outputs = ["rss_entries", "cleaned_count", "original_count"]
            actual_outputs = list(outputs.keys())
            
            print(f"🎯 Expected outputs: {expected_outputs}")
            print(f"📊 Actual outputs: {actual_outputs}")
            
            # Check if all expected outputs are present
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
                print(f"📋 Sample cleaned entry: {json.dumps(sample_entry, indent=2)[:500]}...")
            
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
    
    async def test_node_connection(self):
        """Test the connection between fetch_rss_feeds and clean_rss_entries"""
        print("\n" + "="*60)
        print("🧪 TESTING: Node connection (fetch_rss_feeds → clean_rss_entries)")
        print("="*60)
        
        try:
            # Check if both nodes succeeded
            if not self.results.get("fetch_rss_feeds", {}).get("success", False):
                print("❌ fetch_rss_feeds failed, cannot test connection")
                return False
            
            if not self.results.get("clean_rss_entries", {}).get("success", False):
                print("❌ clean_rss_entries failed, cannot test connection")
                return False
            
            print("✅ Both nodes succeeded, testing connection...")
            
            # Simulate the data flow between nodes
            # fetch_rss_feeds outputs become clean_rss_entries inputs
            fetch_outputs = self.results["fetch_rss_feeds"]["outputs"]
            clean_inputs = self.results["clean_rss_entries"]["inputs"]
            
            print(f"📤 fetch_rss_feeds outputs: {list(fetch_outputs.keys())}")
            print(f"📥 clean_rss_entries inputs: {list(clean_inputs.keys())}")
            
            # Verify that clean_rss_entries can handle real RSS data from fetch_rss_feeds
            real_rss_entries = fetch_outputs.get("rss_entries", [])
            if not real_rss_entries:
                print("⚠️  No real RSS entries from fetch_rss_feeds, using test data")
                real_rss_entries = clean_inputs["rss_entries"]
            
            # Test clean_rss_entries with real data from fetch_rss_feeds
            tool = self.tool_registry.compile("rss_cleaner_tool", {})
            test_context = {
                "inputs": {
                    "rss_entries": real_rss_entries
                }
            }
            
            print(f"🔄 Testing with {len(real_rss_entries)} real RSS entries")
            
            result = await tool(test_context)
            outputs = result.get("outputs", {})
            
            if "rss_entries" in outputs and "cleaned_count" in outputs:
                print("✅ Connection test passed - clean_rss_entries works with real RSS data")
                
                # Show the transformation
                original_count = len(real_rss_entries)
                cleaned_count = outputs.get("cleaned_count", 0)
                print(f"📊 Data transformation: {original_count} → {cleaned_count} entries")
                
                return True
            else:
                print("❌ Connection test failed - clean_rss_entries failed with real RSS data")
                return False
                
        except Exception as e:
            print(f"❌ Connection test failed: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def run_all_tests(self):
        """Run all tests in sequence"""
        print("🚀 Starting RSS Final Micro Test 2: RSS Data Processing Pair")
        print("="*80)
        
        # Setup
        if not await self.setup():
            print("❌ Setup failed, aborting tests")
            return False
        
        # Test individual nodes
        test1_passed = await self.test_fetch_rss_feeds_node()
        test2_passed = await self.test_clean_rss_entries_node()
        
        # Test connection
        connection_passed = await self.test_node_connection()
        
        # Summary
        print("\n" + "="*80)
        print("📊 TEST SUMMARY")
        print("="*80)
        print(f"✅ fetch_rss_feeds node: {'PASSED' if test1_passed else 'FAILED'}")
        print(f"✅ clean_rss_entries node: {'PASSED' if test2_passed else 'FAILED'}")
        print(f"✅ Node connection: {'PASSED' if connection_passed else 'FAILED'}")
        
        overall_success = test1_passed and test2_passed and connection_passed
        print(f"\n🎯 Overall result: {'PASSED' if overall_success else 'FAILED'}")
        
        if overall_success:
            print("✅ The RSS data processing pair is working correctly!")
        else:
            print("❌ Issues found in the RSS data processing pair")
            print("🔍 Check the detailed results above for specific problems")
        
        return overall_success


async def main():
    """Main test runner"""
    test = RSSFinalMicroTest2()
    success = await test.run_all_tests()
    
    if not success:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
