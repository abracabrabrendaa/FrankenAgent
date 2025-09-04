#!/usr/bin/env python3
"""
Test script for PyAnnote authentication and model access
This helps verify that you can access the required models before running the full tool
"""

import os
import sys
from dotenv import load_dotenv
load_dotenv()

def test_pyannote_auth():
    """Test PyAnnote authentication and model access"""
    print("🔐 Testing PyAnnote Authentication")
    print("=" * 50)
    
    # Check environment variable
    hf_token = os.environ.get("HUGGINGFACE_READ") or os.environ.get("HF_READ")
    if not hf_token:
        print("❌ Missing HUGGINGFACE_READ environment variable")
        print("   Set it to your HuggingFace read token")
        return False
    
    print("✅ HuggingFace token found")
    print(f"   Token: {hf_token[:8]}...{hf_token[-4:]}")
    
    try:
        # Test basic imports
        print("\n🔍 Testing PyAnnote imports...")
        from pyannote.audio import Model, Pipeline
        print("✅ PyAnnote imports successful")
        
        # Test segmentation model access
        print("\n🔍 Testing access to pyannote/segmentation-3.0...")
        segmentation_model = Model.from_pretrained(
            "pyannote/segmentation-3.0",
            use_auth_token=hf_token
        )
        print("✅ Segmentation model access confirmed")
        
        # Test diarization pipeline access
        print("\n🔍 Testing access to pyannote/speaker-diarization-3.1...")
        diarization_pipeline = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-3.1",
            use_auth_token=hf_token
        )
        print("✅ Diarization pipeline access confirmed")
        
        print("\n🎉 All PyAnnote models accessible!")
        print("   You can now run the full transcription tool with diarization")
        return True
        
    except Exception as e:
        error_msg = str(e).lower()
        print(f"\n❌ Error: {e}")
        
        if "gated" in error_msg or "private" in error_msg:
            print("\n🔒 Model access denied. You need to:")
            print("   1. Visit https://huggingface.co/pyannote/speaker-diarization-3.1")
            print("   2. Click 'Access repository' and accept the conditions")
            print("   3. Also visit https://huggingface.co/pyannote/segmentation-3.0")
            print("   4. Accept conditions for segmentation model too")
            print("   5. Wait a few minutes for access to propagate")
            print("   6. Ensure your token has 'read' access")
            
        elif "authentication" in error_msg or "token" in error_msg:
            print("\n🔑 Authentication failed:")
            print("   1. Check your HUGGINGFACE_READ token is correct")
            print("   2. Ensure the token has 'read' access")
            print("   3. Try regenerating the token at https://huggingface.co/settings/tokens")
            
        elif "not found" in error_msg:
            print("\n🔍 Model not found:")
            print("   1. Check your internet connection")
            print("   2. Verify the model names are correct")
            print("   3. Check your access permissions")
            
        else:
            print("\n❓ Unexpected error:")
            print("   This might be a network issue or model corruption")
            print("   Try again in a few minutes")
        
        return False

def main():
    """Main function"""
    print("🧪 PyAnnote Authentication Test")
    print("This script tests your access to PyAnnote models")
    print()
    
    success = test_pyannote_auth()
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 Authentication successful! You can now use diarization.")
        print("\nNext steps:")
        print("1. Run: python quick_check.py")
        print("2. Change diarize: False to diarize: True in quick_check.py")
        print("3. Run again to test with speaker diarization")
    else:
        print("❌ Authentication failed. Follow the steps above to fix.")
        print("\nAlternative:")
        print("1. Run: python quick_check.py (without diarization)")
        print("2. This will test transcription only, which doesn't require PyAnnote")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
