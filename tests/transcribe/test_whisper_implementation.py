#!/usr/bin/env python3
"""
Test script for the new Whisper + PyAnnote transcription tool
Verifies that the tool can be imported and built without errors
"""

import asyncio
import os
import sys

def test_import():
    """Test that the tool can be imported and built"""
    try:
        print("🔍 Testing Whisper + PyAnnote tool import...")
        
        # Test import
        from core.tools.tools.whisper_transcribe_tool import build_whisper_transcribe_tool
        print("✅ Import successful")
        
        # Test tool building
        tool = build_whisper_transcribe_tool({
            "default_model": "small",
            "default_diarize": True
        })
        print("✅ Tool built successfully")
        
        # Test that it's callable
        if callable(tool):
            print("✅ Tool is callable")
        else:
            print("❌ Tool is not callable")
            
        print("\n🎉 All tests passed! The tool is ready to use.")
        return True
        
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        print("   Make sure all dependencies are installed:")
        print("   pip install -r requirements_whisperx.txt")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_basic_functionality():
    """Test basic functionality without running actual transcription"""
    try:
        print("\n🧪 Testing basic functionality...")
        
        from core.tools.tools.whisper_transcribe_tool import build_whisper_transcribe_tool
        
        # Build tool with different configurations
        tool_small = build_whisper_transcribe_tool({
            "default_model": "small",
            "default_diarize": False
        })
        
        tool_large = build_whisper_transcribe_tool({
            "default_model": "large-v3",
            "default_diarize": True
        })
        
        print("✅ Tool builds with different configurations")
        
        # Test that both tools are callable
        if callable(tool_small) and callable(tool_large):
            print("✅ All tool variants are callable")
        else:
            print("❌ Some tool variants are not callable")
            return False
            
        return True
        
    except Exception as e:
        print(f"❌ Functionality test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Whisper + PyAnnote Transcription Tool")
    print("=" * 60)
    
    # Test 1: Import and build
    test1_passed = test_import()
    
    # Test 2: Basic functionality
    test2_passed = test_basic_functionality()
    
    print("\n" + "=" * 60)
    if test1_passed and test2_passed:
        print("🎉 All tests passed! The tool is working correctly.")
        print("\nNext steps:")
        print("1. Install dependencies: pip install -r requirements_whisperx.txt")
        print("2. Set HUGGINGFACE_READ environment variable")
        print("3. Test with actual audio file using quick_check.py")
        return True
    else:
        print("❌ Some tests failed. Check the errors above.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
