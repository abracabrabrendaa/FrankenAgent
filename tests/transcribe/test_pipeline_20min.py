#!/usr/bin/env python3
"""
Simple test: extract 20-minute slice and test the whisper pipeline.
"""

import os, sys
import subprocess
import json
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

venv = Path(sys.prefix)
nvidia_root = venv / r"Lib\site-packages\nvidia"
dll_dirs = [
    nvidia_root / "cudnn" / "bin",
    nvidia_root / "cuda_nvrtc" / "bin",
    nvidia_root / "cublas" / "bin",
]

# Prepend to PATH for libs that use the process search path
os.environ["PATH"] = ";".join([str(d) for d in dll_dirs if d.exists()]) + ";" + os.environ["PATH"]

# Also register with the Windows loader (Python 3.8+)
for d in dll_dirs:
    if d.exists() and hasattr(os, "add_dll_directory"):
        os.add_dll_directory(str(d))

# Quick assert: can we load cuDNN directly?
try:
    import ctypes
    ctypes.WinDLL("cudnn_ops_infer64_8.dll")
except OSError as e:
    raise RuntimeError(f"cuDNN not visible to loader: {e}")
def extract_20min_slice():
    """Extract a 20-minute slice from the test file."""
    input_file = "test_file.mkv"
    output_file = "test_20min.mkv"
    
    if not Path(input_file).exists():
        print(f"❌ Input file {input_file} not found!")
        return None
    
    print(f"🎬 Extracting 20-minute slice from {input_file}...")
    
    cmd = [
        "ffmpeg", "-y",
        "-i", input_file,
        "-t", "1200",  # 20 minutes = 1200 seconds
        "-c", "copy",
        output_file
    ]
    
    try:
        subprocess.run(cmd, check=True, capture_output=True)
        print(f"✅ Created {output_file}")
        return output_file
    except subprocess.CalledProcessError:
        print("⚠️ Stream copy failed, trying re-encode...")
        cmd = [
            "ffmpeg", "-y",
            "-i", input_file,
            "-t", "1200",
            "-c:v", "libx264", "-c:a", "aac",
            output_file
        ]
        try:
            subprocess.run(cmd, check=True, capture_output=True)
            print(f"✅ Created {output_file} (re-encoded)")
            return output_file
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to create slice: {e}")
            return None

def test_pipeline(slice_file):
    """Test the pipeline on the slice."""
    print(f"🔍 Testing pipeline on {slice_file}...")
    
    # Use the same interpreter so child inherits the exact env
    import sys
    print(f"🐍 Using interpreter: {sys.executable}")
    
    # Test with diarization (you're testing diarization, so don't pass --no-diarize)
    print("🎤 Testing with diarization...")
    cmd = [
        sys.executable, "core/tools/tools/whisper_pipeline.py",
        "test_5min.wav",  # Use WAV instead of MKV for diarization
        "--model", "large-v3",
        "--device", "cuda",  # Test diarize-first approach with CUDA
        "--chunk-sec", "300",  # 5-minute chunks
        "--overlap-sec", "3",
        "--out", "test_5min_result.json"
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        print("📋 Pipeline Output:")
        print("=" * 50)
        if result.stdout:
            print("STDOUT:")
            print(result.stdout)
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
        print("=" * 50)
        
        if result.returncode == 0:
            print("✅ Pipeline completed!")
            
            # Check output
            with open("test_5min_result.json", "r") as f:
                output = json.load(f)
            
            print(f"📊 Results:")
            print(f"  - OK: {output.get('ok', 'N/A')}")
            print(f"  - Language: {output.get('language', 'N/A')}")
            print(f"  - Text: {len(output.get('text', ''))} chars")
            print(f"  - Segments: {len(output.get('segments', []))}")
            
            if output.get('text'):
                print(f"  - Preview: {output['text'][:100]}...")
            else:
                print("  - ⚠️ No text generated!")
                
        else:
            print(f"❌ Pipeline failed with return code: {result.returncode}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def main():
    print("🚀 Testing Pipeline on 20-minute slice")
    print("=" * 40)
    
    # Extract slice
    slice_file = extract_20min_slice()
    if not slice_file:
        return
    
    # Test pipeline
    test_pipeline(slice_file)
    
    print("\n🏁 Done!")

if __name__ == "__main__":
    main()
