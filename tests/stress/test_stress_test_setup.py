#!/usr/bin/env python3
"""
Smoke test for stress test setup
Validates configuration and imports without running the full workflow
"""

import sys
import os
import json
from pathlib import Path

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_config_loading():
    """Test that the stress test config can be loaded"""
    print("🔍 Testing stress test configuration...")
    
    config_path = Path("config/workflows/stress_test_iterative_parallel.json")
    if not config_path.exists():
        print(f"❌ Config file not found: {config_path}")
        return False
    
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        # Validate basic structure
        required_fields = ["name", "nodes", "edges", "max_iterations"]
        for field in required_fields:
            if field not in config:
                print(f"❌ Missing required field: {field}")
                return False
        
        print(f"✅ Config loaded successfully: {config['name']}")
        print(f"   - Nodes: {len(config['nodes'])}")
        print(f"   - Edges: {len(config['edges'])}")
        print(f"   - Max iterations: {config['max_iterations']}")
        
        # Check for our specific test features
        node_names = [node['name'] for node in config['nodes']]
        expected_nodes = [
            "iteration_counter", "parallel_processor_1", "parallel_processor_2", 
            "parallel_processor_3", "state_validator", "results_aggregator", "router"
        ]
        
        for expected in expected_nodes:
            if expected not in node_names:
                print(f"❌ Missing expected node: {expected}")
                return False
        
        print("✅ All expected nodes present")
        
        # Check for stats field in parallel processors
        stats_count = 0
        for node in config['nodes']:
            if node['name'].startswith('parallel_processor_'):
                if 'stats' in node.get('outputs', []):
                    stats_count += 1
        
        if stats_count == 3:
            print("✅ All parallel processors have stats field (reducer conflict test)")
        else:
            print(f"❌ Only {stats_count}/3 parallel processors have stats field")
            return False
        
        # Check for deterministic router
        router_node = next((n for n in config['nodes'] if n['name'] == 'router'), None)
        if router_node and 'conditions' in router_node.get('config', {}):
            print("✅ Router has deterministic conditions")
        else:
            print("❌ Router missing deterministic conditions")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Error loading config: {e}")
        return False

def test_schema_updates():
    """Test that the state schema includes our new fields"""
    print("\n🔍 Testing state schema updates...")
    
    try:
        from core.workflows.default.state_schema import build_simple_workflow_schema
        from core.workflows.default.workflow_config import WorkflowConfig, WorkflowNode
        
        # Create a minimal config for testing
        test_node = WorkflowNode(
            name="test_node",
            node_type="test",
            outputs=["iteration_count", "stats", "processed_data_1"],
            inputs=[]
        )
        test_config = WorkflowConfig(name="test", nodes=[test_node])
        
        # Build schema
        State = build_simple_workflow_schema(test_config)
        
        # Check that our fields are in the schema
        annotations = State.__annotations__
        
        if "iteration_count" in annotations:
            print("✅ iteration_count field in schema")
        else:
            print("❌ iteration_count field missing from schema")
            return False
        
        if "stats" in annotations:
            print("✅ stats field in schema (reducer conflict test)")
        else:
            print("❌ stats field missing from schema")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing schema: {e}")
        return False

def test_mixin_imports():
    """Test that the updated mixin can be imported"""
    print("\n🔍 Testing mixin imports...")
    
    try:
        from core.tools.node_types.base.universal_utilities_mixin import UniversalUtilitiesMixin
        print("✅ UniversalUtilitiesMixin imports successfully")
        
        # Test basic instantiation
        mixin = UniversalUtilitiesMixin()
        print("✅ UniversalUtilitiesMixin instantiates successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Error importing mixin: {e}")
        return False

def test_stress_test_runner():
    """Test that the stress test runner can be imported"""
    print("\n🔍 Testing stress test runner...")
    
    try:
        from core.workflows.stress_test.iterative_parallel_stress_test import IterativeParallelStressTest
        print("✅ IterativeParallelStressTest imports successfully")
        
        # Test basic instantiation
        stress_test = IterativeParallelStressTest(display_mode="minimal")
        print("✅ IterativeParallelStressTest instantiates successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Error importing stress test runner: {e}")
        return False

def main():
    """Run all smoke tests"""
    print("🚀 Stress Test Setup Smoke Test")
    print("=" * 50)
    
    tests = [
        ("Config Loading", test_config_loading),
        ("Schema Updates", test_schema_updates),
        ("Mixin Imports", test_mixin_imports),
        ("Stress Test Runner", test_stress_test_runner),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n--- {test_name} ---")
        if test_func():
            passed += 1
        else:
            print(f"❌ {test_name} failed")
    
    print(f"\n📊 Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All smoke tests passed! Stress test setup is ready.")
        print("\nNext steps:")
        print("1. Run: python core/workflows/stress_test/iterative_parallel_stress_test.py")
        print("2. For multiple runs: python core/workflows/stress_test/iterative_parallel_stress_test.py multiple")
    else:
        print("❌ Some smoke tests failed. Please fix issues before running full stress test.")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main()) 