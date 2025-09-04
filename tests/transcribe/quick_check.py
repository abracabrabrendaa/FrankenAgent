#!/usr/bin/env python3
"""
Quick test script for faster-whisper + PyAnnote transcription tool
Tests the builder pattern implementation with GPU optimization
"""

import asyncio
import os
import torch
from core.tools.tools.whisper_transcribe_tool import build_whisper_transcribe_tool
from dotenv import load_dotenv
load_dotenv()

def check_gpu_availability():
    """Check GPU availability and provide recommendations"""
    print("🔍 Checking GPU availability...")
    
    # Check which PyTorch installation we're using
    try:
        import torch
        print(f"🔍 PyTorch location: {torch.__file__}")
        print(f"🔍 PyTorch version: {torch.__version__}")
        
        if torch.cuda.is_available():
            gpu_count = torch.cuda.device_count()
            current_device = torch.cuda.current_device()
            gpu_name = torch.cuda.get_device_name(current_device)
            gpu_memory = torch.cuda.get_device_properties(current_device).total_memory / 1024**3
            
            print(f"✅ GPU detected: {gpu_name}")
            print(f"   Device: {current_device}/{gpu_count}")
            print(f"   Memory: {gpu_memory:.1f} GB")
            
            # Recommend model based on GPU memory
            if gpu_memory >= 8:
                recommended_model = "large-v3"
                print(f"   💡 Recommended model: {recommended_model} (high accuracy)")
            elif gpu_memory >= 4:
                recommended_model = "medium"
                print(f"   💡 Recommended model: {recommended_model} (balanced)")
            else:
                recommended_model = "small"
                print(f"   💡 Recommended model: {recommended_model} (memory efficient)")
                
            return True, recommended_model
        else:
            print("⚠️  No GPU detected - using CPU (will be slower)")
            print("   💡 Recommended model: small (CPU optimized)")
            print("\n🔍 Debugging info:")
            print(f"   torch.cuda.is_available(): {torch.cuda.is_available()}")
            print(f"   torch.backends.cuda.is_built(): {torch.backends.cuda.is_built()}")
            return False, "small"
            
    except ImportError as e:
        print(f"❌ PyTorch import error: {e}")
        return False, "small"
    except Exception as e:
        print(f"❌ GPU check error: {e}")
        return False, "small"

async def test_whisper_tool():
    """Test the faster-whisper + PyAnnote transcription tool"""
    
    # Check GPU availability first
    has_gpu, recommended_model = check_gpu_availability()
    
    # Check if we have the required environment variable
    hf_token = os.environ.get("HUGGINGFACE_READ") or os.environ.get("HF_READ")
    if not hf_token:
        print("❌ Missing HUGGINGFACE_READ environment variable")
        print("   Set it to your HuggingFace read token for pyannote diarization")
        print("\n💡 To get access to PyAnnote models:")
        print("   1. Visit https://huggingface.co/pyannote/speaker-diarization-3.1")
        print("   2. Click 'Access repository' and accept the conditions")
        print("   3. Go to https://huggingface.co/settings/tokens")
        print("   4. Create a new token with 'read' access")
        print("   5. Set: export HUGGINGFACE_READ=your_token_here")
        return
    
    print("✅ HuggingFace token found")
    
    # Ask user if they want to test without diarization first
    print("\n🔍 PyAnnote models require special access. You can:")
    print("   1. Test with diarization (requires model access)")
    print("   2. Test without diarization (transcription only)")
    
    # For now, let's test without diarization to ensure the basic functionality works
    print("\n🔄 Testing with diarization...")
    print("🚀 Using faster-whisper for improved performance and memory efficiency!")
    
    # Build the tool with transcription-only configuration
    tool = build_whisper_transcribe_tool({
        "default_model": recommended_model,
        "default_diarize": True  # Disable diarization for initial test
    })
    
    print("✅ Tool built successfully")
    
    # Test inputs
    # Use absolute path to avoid any working directory issues
    current_dir = os.getcwd()
    file_path = os.path.join(current_dir, "test_file.mkv")
    
    test_inputs = {
        "thread_id": "test_123",
        "inputs": {
            "file_path": file_path,
            "model": recommended_model,  # Use GPU-optimized model
            "diarize": True,  # Disable diarization for initial test
            "save_rttm": True,  # No RTTM needed without diarization
        }
    }
    
    print(f"🔍 Using absolute file path: {file_path}")
    print(f"🔍 Absolute path exists: {os.path.exists(file_path)}")
    print(f"🎯 Using model: {recommended_model}")
    print(f"🚀 Device: {'GPU (CUDA)' if has_gpu else 'CPU'}")
    print(f"🎤 Diarization: Enabled")
    print(f"⚡ Engine: faster-whisper (2-4x faster than OpenAI Whisper)")
    
    print("\n🚀 Running transcription...")
    print("   This may take a while depending on your hardware...")
    
    try:
        # Run the tool
        result = await tool(test_inputs)
        
        print("✅ Transcription completed successfully!")
        print(f"📊 Results: {result}")
        
        # Check if outputs exist
        if "outputs" in result:
            outputs = result["outputs"]
            print(f"✅ Language detected: {outputs.get('language', 'unknown')}")
            print(f"✅ Device used: {outputs.get('device', 'unknown')}")
            print(f"✅ Model used: {outputs.get('model', 'unknown')}")
            print(f"✅ Speakers detected: {outputs.get('speakers', [])}")
            print(f"✅ Number of segments: {len(outputs.get('segments', []))}")
            
            print("\n🎉 Basic transcription test passed!")
            print("\n💡 To test with diarization:")
            print("   1. Ensure you have access to PyAnnote models")
            print("   2. Change 'diarize': False to 'diarize': True in the test")
            print("   3. Run the test again")
            
        else:
            print("❌ No outputs in result")
            
    except Exception as e:
        print(f"❌ Error during transcription: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_whisper_tool())
