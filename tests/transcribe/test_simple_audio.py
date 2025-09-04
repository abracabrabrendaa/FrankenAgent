#!/usr/bin/env python3
"""
Simple audio transcription test
Tests GPU detection and basic transcription without complex audio formats
"""

import asyncio
import os
import torch
from core.tools.tools.whisper_transcribe_tool import build_whisper_transcribe_tool

def check_gpu_debug():
    """Debug GPU detection issues"""
    print("🔍 GPU Detection Debug")
    print("=" * 50)
    
    try:
        import torch
        print(f"✅ PyTorch imported successfully")
        print(f"📁 PyTorch location: {torch.__file__}")
        print(f"📦 PyTorch version: {torch.__version__}")
        print(f"🔧 CUDA available: {torch.cuda.is_available()}")
        print(f"🔧 CUDA built: {torch.backends.cuda.is_built()}")
        
        if torch.cuda.is_available():
            print(f"🎮 GPU count: {torch.cuda.device_count()}")
            print(f"🎮 Current device: {torch.cuda.current_device()}")
            print(f"🎮 Device name: {torch.cuda.get_device_name(0)}")
            
            # Test CUDA operations
            try:
                x = torch.randn(100, 100).cuda()
                y = torch.randn(100, 100).cuda()
                z = torch.mm(x, y)
                print("✅ CUDA operations working")
                return True
            except Exception as e:
                print(f"❌ CUDA operations failed: {e}")
                return False
        else:
            print("❌ CUDA not available")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

async def test_simple_transcription():
    """Test transcription with a simple approach"""
    print("\n🧪 Testing Simple Transcription")
    print("=" * 50)
    
    # Check GPU first
    gpu_available = check_gpu_debug()
    
    if not gpu_available:
        print("\n⚠️  GPU not available, but let's test CPU transcription")
    
    # Build tool
    tool = build_whisper_transcribe_tool({
        "default_model": "tiny",  # Use smallest model for testing
        "default_diarize": False
    })
    
    print("✅ Tool built successfully")
    
    # Check if we have any audio files
    audio_extensions = ['.wav', '.mp3', '.m4a', '.flac']
    audio_files = []
    
    for ext in audio_extensions:
        for file in os.listdir('.'):
            if file.endswith(ext):
                audio_files.append(file)
    
    if not audio_files:
        print("❌ No audio files found in current directory")
        print("💡 Supported formats: .wav, .mp3, .m4a, .flac")
        print("💡 Place an audio file in this directory to test")
        return
    
    print(f"🎵 Found audio files: {audio_files}")
    
    # Test with first audio file
    test_file = audio_files[0]
    print(f"🎯 Testing with: {test_file}")
    
    test_inputs = {
        "thread_id": "test_123",
        "inputs": {
            "file_path": test_file,
            "model": "tiny",
            "diarize": False
        }
    }
    
    try:
        print("🚀 Running transcription...")
        result = await tool(test_inputs)
        
        print("✅ Transcription completed!")
        if "outputs" in result:
            outputs = result["outputs"]
            print(f"📊 Language: {outputs.get('language', 'unknown')}")
            print(f"📊 Device: {outputs.get('device', 'unknown')}")
            print(f"📊 Model: {outputs.get('model', 'unknown')}")
            print(f"📊 Text preview: {outputs.get('text', '')[:100]}...")
        
    except Exception as e:
        print(f"❌ Transcription failed: {e}")
        import traceback
        traceback.print_exc()

def main():
    """Main function"""
    print("🧪 Simple Audio Transcription Test")
    print("This script tests GPU detection and basic transcription")
    print()
    
    # Run the test
    asyncio.run(test_simple_transcription())

if __name__ == "__main__":
    main()
