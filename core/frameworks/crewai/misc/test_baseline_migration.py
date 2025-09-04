#!/usr/bin/env python3

"""
Test script for baseline workflow migration to Serper.dev
"""

import os
import json
from dotenv import load_dotenv
from crew_core.broad_search_baseline import create_broad_search_baseline

load_dotenv()

def test_baseline_migration():
    """Test the migrated baseline workflow"""
    print("🧪 Testing Baseline Workflow Migration to Serper.dev")
    print("=" * 60)
    
    # Check environment variables
    if not os.getenv("SERPER_API_KEY"):
        print("❌ SERPER_API_KEY not set")
        return False
    
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ OPENAI_API_KEY not set")
        return False
    
    print("✅ Environment variables configured")
    
    try:
        # Create the baseline workflow
        print("🔧 Creating baseline workflow...")
        crew = create_broad_search_baseline()
        
        if not crew:
            print("❌ Failed to create baseline workflow")
            return False
        
        print("✅ Baseline workflow created successfully")
        
        # Run the workflow
        print("🚀 Running baseline workflow...")
        result = crew.kickoff()
        
        print("✅ Baseline workflow completed successfully")
        print(f"📊 Result length: {len(str(result))} characters")
        
        # Extract metrics from result
        from crew_core.crew_logger import extract_metrics_from_text
        metrics = extract_metrics_from_text(str(result))
        
        if metrics:
            print("📈 Extracted Metrics:")
            for key, value in metrics.items():
                print(f"   {key}: {value}")
        
        return True
        
    except Exception as e:
        print(f"❌ Baseline workflow test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run the migration test"""
    print("🔄 Testing Baseline Migration to Serper.dev")
    print("=" * 60)
    
    success = test_baseline_migration()
    
    print("\n" + "=" * 60)
    print("📊 Migration Test Results:")
    print(f"   Baseline Migration: {'✅ PASS' if success else '❌ FAIL'}")
    
    if success:
        print("\n🎉 Baseline migration to Serper.dev successful!")
        print("   Ready to proceed with full workflow migration.")
    else:
        print("\n⚠️  Baseline migration failed. Please check the errors above.")

if __name__ == "__main__":
    main() 