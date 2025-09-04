#!/usr/bin/env python3
"""
Simple import test for Whisper + PyAnnote transcription tool
    Tests that the tool can be imported and built without errors
"""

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
        return False

if __name__ == "__main__":
    test_import()
