#!/usr/bin/env python3
"""
Test effects system with rss_final workflow
"""

import json
import sys
import os

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.workflows.main.utils.workflow_config import WorkflowConfig
from core.frameworks.langgraph.core.graph.effects_injector import inject_policy_effects

def test_rss_effects():
    """Test that effects system works with rss_final workflow"""
    
    # Load the rss_final workflow
    workflow_path = "config/workflows/rss_final.json"
    
    try:
        with open(workflow_path, 'r') as f:
            workflow_data = json.load(f)
        
        print(f"✅ Loaded workflow: {workflow_data['name']}")
        print(f"📋 Description: {workflow_data['description']}")
        print(f"🔗 Nodes: {len(workflow_data['nodes'])}")
        print(f"🔗 Edges: {len(workflow_data['edges'])}")
        
        # Create WorkflowConfig object
        config = WorkflowConfig(**workflow_data)
        
        # Check nodes before injection
        nodes_before = list(config.iter_nodes())
        edges_before = list(config.iter_edges())
        
        print(f"\n🔍 Before effects injection:")
        print(f"   Nodes: {[n.name for n in nodes_before]}")
        print(f"   Edges: {[(e.from_node, e.to_node) for e in edges_before]}")
        
        # Check which nodes have effects
        nodes_with_effects = []
        for node in nodes_before:
            effects = getattr(node, 'effects', None)
            if effects:
                nodes_with_effects.append((node.name, effects))
                print(f"   📤 {node.name} has effects: {effects}")
        
        if not nodes_with_effects:
            print("❌ No nodes with effects found!")
            return False
        
        # Inject effects
        print(f"\n🔧 Injecting effects...")
        inject_policy_effects(config)
        
        # Check nodes after injection
        nodes_after = list(config.iter_nodes())
        edges_after = list(config.iter_edges())
        
        print(f"\n🔍 After effects injection:")
        print(f"   Nodes: {[n.name for n in nodes_after]}")
        print(f"   Edges: {[(e.from_node, e.to_node) for e in edges_after]}")
        
        # Look for tee nodes
        tee_nodes = [n.name for n in nodes_after if n.name.startswith('__tee__')]
        if tee_nodes:
            print(f"   🎯 Tee nodes created: {tee_nodes}")
        else:
            print("   ❌ No tee nodes created!")
            return False
        
        # Check postprocess on producer nodes
        for node in nodes_after:
            if hasattr(node, 'postprocess') and node.postprocess:
                print(f"   📝 {node.name} has postprocess: {node.postprocess}")
        
        print(f"\n✅ Effects injection test PASSED!")
        return True
        
    except Exception as e:
        print(f"❌ Effects injection test FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🧪 Testing RSS Final Effects System")
    print("=" * 50)
    
    success = test_rss_effects()
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 SUCCESS: RSS Final effects system is working!")
    else:
        print("💥 FAILED: RSS Final effects system has issues!")
    
    sys.exit(0 if success else 1)
